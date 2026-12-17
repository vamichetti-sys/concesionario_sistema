from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from clientes.models import Cliente

from . import bcra
from .forms import ConsultaForm, EleccionLineaForm, LineaCreditoForm
from .models import ConsultaCrediticia, LineaCredito


def _cliente_por_cuil(cuil):
    """Busca un único cliente cuyo DNI/CUIT coincida con el CUIL consultado."""
    dni = cuil[2:10].lstrip("0")
    candidatos = [
        c for c in Cliente.objects.exclude(dni_cuit__isnull=True).exclude(dni_cuit="")
        if bcra.limpiar_cuil(c.dni_cuit) in (cuil,)
        or bcra.limpiar_cuil(c.dni_cuit).lstrip("0") == dni
    ]
    return candidatos[0] if len(candidatos) == 1 else None


def lineas_disponibles(tipo=None, anio=None):
    hoy = timezone.localdate()
    qs = LineaCredito.objects.filter(activa=True).filter(
        Q(vigente_hasta__isnull=True) | Q(vigente_hasta__gte=hoy)
    )
    if tipo in ("0km", "usado"):
        qs = qs.filter(tipo__in=[tipo, "ambos"])
    if anio:
        qs = qs.filter(Q(anio_minimo__isnull=True) | Q(anio_minimo__lte=anio))
    return qs


# ==========================================================
# CONSULTA (formulario + últimas consultas)
# ==========================================================
@login_required
def consulta(request):
    if request.method == "POST":
        form = ConsultaForm(request.POST)
        if form.is_valid():
            cuil = form.cleaned_data["cuil"]
            try:
                resultado = bcra.consultar(cuil)
            except bcra.ErrorBCRA as e:
                messages.error(request, str(e))
            else:
                resultado["consultado"] = timezone.now().isoformat()
                semaforo, peor = bcra.calcular_semaforo(resultado)
                denominacion = (
                    (resultado.get("deudas") or {}).get("denominacion")
                    or (resultado.get("cheques") or {}).get("denominacion")
                    or ""
                )
                c = ConsultaCrediticia.objects.create(
                    cliente=form.cleaned_data["cliente"] or _cliente_por_cuil(cuil),
                    cuil=cuil,
                    denominacion=denominacion,
                    usuario=request.user,
                    autorizada=True,
                    tipo_vehiculo=form.cleaned_data["tipo_vehiculo"] or "",
                    anio_vehiculo=form.cleaned_data["anio_vehiculo"],
                    resultado=resultado,
                    semaforo=semaforo,
                    peor_situacion=peor,
                )
                return redirect("acreditacion:detalle", pk=c.pk)
    else:
        inicial = {}
        cliente_id = request.GET.get("cliente")
        if cliente_id and cliente_id.isdigit():
            cli = Cliente.objects.filter(pk=cliente_id).first()
            if cli:
                inicial["cliente"] = cli
                if len(bcra.limpiar_cuil(cli.dni_cuit)) == 11:
                    inicial["cuil"] = bcra.formatear_cuil(cli.dni_cuit)
        form = ConsultaForm(initial=inicial)

    ultimas = ConsultaCrediticia.objects.select_related("cliente", "usuario", "linea_elegida")[:15]
    return render(request, "acreditacion/consulta.html", {"form": form, "ultimas": ultimas})


# ==========================================================
# RESULTADO DE UNA CONSULTA
# ==========================================================
@login_required
def detalle(request, pk):
    c = get_object_or_404(ConsultaCrediticia.objects.select_related("cliente", "usuario", "linea_elegida"), pk=pk)

    if request.method == "POST":
        form = EleccionLineaForm(request.POST, instance=c)
        if form.is_valid():
            form.save()
            messages.success(request, "Consulta actualizada.")
            return redirect("acreditacion:detalle", pk=c.pk)
    else:
        form = EleccionLineaForm(instance=c)

    periodo, entidades = bcra.entidades_ultimo_periodo(c.resultado)
    cheques = bcra.cheques_rechazados(c.resultado)
    motivos = []
    if (c.peor_situacion or 0) >= 3:
        motivos.append(f"Tiene deudas en situación {c.peor_situacion}")
    impagos = sum(1 for ch in cheques if not ch["pagado"])
    if impagos:
        motivos.append(f"{impagos} cheque(s) rechazado(s) sin pagar")
    return render(request, "acreditacion/detalle.html", {
        "c": c,
        "cuil_formateado": bcra.formatear_cuil(c.cuil),
        "periodo": periodo,
        "entidades": entidades,
        "total_deuda": sum(e["monto"] for e in entidades),
        "cheques": cheques,
        "motivo_rojo": " y ".join(motivos) + "." if motivos else "",
        "lineas": lineas_disponibles(c.tipo_vehiculo, c.anio_vehiculo),
        "form": form,
    })


# ==========================================================
# ELIMINAR CONSULTA (definitivo)
# ==========================================================
@login_required
def eliminar_consulta(request, pk):
    c = get_object_or_404(ConsultaCrediticia, pk=pk)
    if request.method == "POST":
        c.delete()
        messages.success(request, "Consulta eliminada.")
        destino = request.POST.get("next") or ""
        if destino.startswith("/") and not destino.startswith("//") and f"/consulta/{pk}/" not in destino:
            return redirect(destino)
        return redirect("acreditacion:historial")
    return redirect("acreditacion:detalle", pk=pk)


# ==========================================================
# HISTORIAL
# ==========================================================
@login_required
def historial(request):
    qs = ConsultaCrediticia.objects.select_related("cliente", "usuario", "linea_elegida")
    q = (request.GET.get("q") or "").strip()
    if q:
        digitos = bcra.limpiar_cuil(q)
        filtro = Q(denominacion__icontains=q) | Q(cliente__nombre_completo__icontains=q)
        if len(digitos) >= 4:
            filtro |= Q(cuil__contains=digitos)
        qs = qs.filter(filtro)
    sem = request.GET.get("semaforo")
    if sem in ("verde", "amarillo", "rojo"):
        qs = qs.filter(semaforo=sem)
    return render(request, "acreditacion/historial.html", {"consultas": qs[:300], "q": q, "sem": sem})


# ==========================================================
# LÍNEAS DE CRÉDITO
# ==========================================================
@login_required
def lineas(request):
    return render(request, "acreditacion/lineas.html", {"lineas": LineaCredito.objects.all()})


@login_required
def linea_form(request, pk=None):
    linea = get_object_or_404(LineaCredito, pk=pk) if pk else None
    if request.method == "POST":
        form = LineaCreditoForm(request.POST, instance=linea)
        if form.is_valid():
            obj = form.save()
            messages.success(request, f"Línea «{obj}» guardada.")
            return redirect("acreditacion:lineas")
    else:
        form = LineaCreditoForm(instance=linea)
    return render(request, "acreditacion/linea_form.html", {
        "form": form, "linea": linea,
        "titulo": f"Editar línea – {linea}" if linea else "Nueva línea de crédito",
    })


@login_required
def linea_toggle(request, pk):
    linea = get_object_or_404(LineaCredito, pk=pk)
    if request.method == "POST":
        linea.activa = not linea.activa
        linea.save(update_fields=["activa", "actualizada"])
        messages.success(request, f"Línea «{linea}» {'activada' if linea.activa else 'desactivada'}.")
    return redirect("acreditacion:lineas")
