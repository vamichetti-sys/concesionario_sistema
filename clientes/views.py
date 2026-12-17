from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum, F
from django.db.models.functions import Coalesce
from decimal import Decimal
from django.utils import timezone
from django.http import JsonResponse

from .models import Cliente
from .forms import ClienteForm
from cuentas.models import CuentaCorriente, CuotaPlan
from ventas.models import Venta
from boletos.models import BoletoCompraventa


# ==========================================================
# LISTA DE CLIENTES
# ==========================================================
@login_required(login_url='ingreso')
def lista_clientes(request):
    query = request.GET.get('q', '')

    clientes = Cliente.objects.filter(activo=True).order_by('nombre_completo')

    if query:
        clientes = clientes.filter(
            Q(nombre_completo__icontains=query) |
            Q(telefono__icontains=query) |
            Q(email__icontains=query)
        )

    hoy = timezone.now().date()
    clientes_con_estado = []

    for cliente in clientes:
        estado_pago = 'verde'
        dias_mora = 0

        # 👉 SOLO CUENTA ACTIVA (no cerrada)
        cuenta_activa = (
            CuentaCorriente.objects
            .filter(cliente=cliente)
            .exclude(estado='cerrada')
            .first()
        )

        if cuenta_activa:
            cuotas_vencidas = CuotaPlan.objects.filter(
                plan__cuenta=cuenta_activa,
                estado='pendiente',
                vencimiento__lt=hoy
            ).annotate(
                _total_pagado=Coalesce(Sum("pagos__monto_aplicado"), Decimal("0"))
            ).filter(monto__gt=F("_total_pagado"))

            if cuotas_vencidas.exists():
                cuota_mas_antigua = cuotas_vencidas.order_by('vencimiento').first()
                dias_mora = (hoy - cuota_mas_antigua.vencimiento).days

                if dias_mora <= 30:
                    estado_pago = 'amarillo'
                else:
                    estado_pago = 'rojo'

        clientes_con_estado.append({
            'cliente': cliente,
            'estado_pago': estado_pago,
            'dias_mora': dias_mora,
        })

    return render(
        request,
        'clientes/lista_clientes.html',
        {
            'clientes_con_estado': clientes_con_estado,
            'query': query,
        }
    )


@login_required
def pdf_lista_clientes(request):
    from datetime import date
    from reportes.pdf_utils import render_pdf_listado

    query = request.GET.get('q', '')
    clientes = Cliente.objects.filter(activo=True).order_by('nombre_completo')
    if query:
        clientes = clientes.filter(
            Q(nombre_completo__icontains=query) |
            Q(telefono__icontains=query) |
            Q(email__icontains=query)
        )

    filas = [
        [
            c.nombre_completo,
            c.dni_cuit or "—",
            c.telefono or "—",
            c.email or "—",
        ]
        for c in clientes
    ]

    return render_pdf_listado(
        filename="clientes.pdf",
        titulo="Listado de Clientes",
        subtitulo=(f"Búsqueda: «{query}» – " if query else "") + f"{len(filas)} cliente(s)",
        columnas=["Nombre", "DNI / CUIT", "Teléfono", "Email"],
        filas=filas,
        pie=f"Generado el {date.today().strftime('%d/%m/%Y')}",
    )


# ==========================================================
# ALTA DE CLIENTE
# ==========================================================
@login_required(login_url='ingreso')
def crear_cliente(request):
    if request.method == 'POST':
        form = ClienteForm(request.POST)
        if form.is_valid():
            cliente = form.save()
            messages.success(request, "Cliente creado correctamente.")
            return redirect('clientes:detalle_cliente', cliente_id=cliente.id)
    else:
        form = ClienteForm()

    return render(
        request,
        'clientes/crear_cliente.html',
        {
            'form': form
        }
    )


# ==========================================================
# DETALLE / FICHA DE CLIENTE
# (CUENTA ACTIVA + HISTORIAL + BOLETOS PDF)
# ==========================================================
@login_required(login_url='ingreso')
def detalle_cliente(request, cliente_id):
    # No exigimos activo=True: un cliente desactivado igual puede tener cuentas
    # corrientes / historial que se necesitan consultar desde la lista.
    cliente = get_object_or_404(Cliente, id=cliente_id)

    # CUENTAS ACTIVAS (al_dia / deuda) — un cliente puede tener varios negocios
    # (un auto comprado por cuenta). Mostramos TODAS, no solo la primera.
    cuentas_activas = list(
        CuentaCorriente.objects
        .filter(cliente=cliente)
        .exclude(estado='cerrada')
        .select_related('venta', 'venta__vehiculo')
        .prefetch_related('planes')
        .order_by('-creada')
    )
    # Compatibilidad: algunos lugares siguen usando una sola cuenta.
    cuenta_activa = cuentas_activas[0] if cuentas_activas else None

    # HISTORIAL (cuentas cerradas)
    cuentas_historial = (
        CuentaCorriente.objects
        .filter(cliente=cliente, estado='cerrada')
        .select_related('venta', 'venta__vehiculo')
        .order_by('-creada')
    )

    # BOLETOS DEL CLIENTE (PDF)
    boletos = (
        BoletoCompraventa.objects
        .filter(cliente=cliente)
        .select_related('vehiculo', 'cuenta_corriente')
        .order_by('-creado')
    )

    tiene_venta_0km = Venta.objects.filter(
        cliente=cliente,
        vehiculo__es_0km=True
    ).exists()

    # HISTORIAL DE CONSULTAS CREDITICIAS (BCRA) – solo con permiso al módulo
    from permisos.access import puede_ver_clave
    ver_acreditacion = puede_ver_clave(request.user, "acreditacion")
    consultas_crediticias = (
        cliente.consultas_crediticias.select_related("usuario", "linea_elegida")[:20]
        if ver_acreditacion else []
    )

    return render(
        request,
        'clientes/detalle_cliente.html',
        {
            'cliente': cliente,
            'ver_acreditacion': ver_acreditacion,
            'consultas_crediticias': consultas_crediticias,
            'cuenta_activa': cuenta_activa,
            'cuentas_activas': cuentas_activas,
            'cuentas_historial': cuentas_historial,
            'boletos': boletos,
            'tiene_venta_0km': tiene_venta_0km,
        }
    )


# ==========================================================
# EDITAR CLIENTE
# ==========================================================
@login_required(login_url='ingreso')
def editar_cliente(request, cliente_id):
    cliente = get_object_or_404(Cliente, id=cliente_id)

    if request.method == 'POST':
        form = ClienteForm(request.POST, instance=cliente)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Datos del cliente actualizados correctamente."
            )
            return redirect(
                'clientes:detalle_cliente',
                cliente_id=cliente.id
            )
    else:
        form = ClienteForm(instance=cliente)

    return render(
        request,
        'clientes/editar_cliente.html',
        {
            'cliente': cliente,
            'form': form
        }
    )


# ==========================================================
# DESACTIVAR CLIENTE (ELIMINACIÓN LÓGICA)
# ==========================================================
@login_required(login_url='ingreso')
def desactivar_cliente(request, cliente_id):
    cliente = get_object_or_404(Cliente, id=cliente_id)

    # VALIDACIÓN: No desactivar si tiene cuenta activa
    if CuentaCorriente.objects.filter(cliente=cliente).exclude(estado='cerrada').exists():
        messages.error(
            request,
            f"No se puede desactivar a {cliente.nombre_completo} porque tiene una cuenta corriente activa."
        )
        return redirect('clientes:detalle_cliente', cliente_id=cliente.id)

    cliente.activo = False
    cliente.save()

    messages.success(
        request,
        f"El cliente {cliente.nombre_completo} fue desactivado correctamente."
    )

    return redirect('clientes:lista_clientes')


# ==========================================================
# API CLIENTE
# ==========================================================
@login_required(login_url='ingreso')
def cliente_json(request, cliente_id):
    # Verificar que esté activo
    cliente = get_object_or_404(Cliente, id=cliente_id, activo=True)

    return JsonResponse({
        "nombre_completo": cliente.nombre_completo,
        "dni": cliente.dni_cuit or "",
        "direccion": cliente.direccion or "",
    })


# ==========================================================
# API CLIENTE (BOLETOS – AUTOCOMPLETADO)
# ==========================================================
@login_required(login_url='ingreso')
def cliente_datos_ajax(request):
    cliente_id = request.GET.get("cliente_id")
    
    # VALIDACIÓN
    if not cliente_id:
        return JsonResponse({"error": "cliente_id requerido"}, status=400)

    try:
        cliente = Cliente.objects.get(id=cliente_id, activo=True)
    except Cliente.DoesNotExist:
        return JsonResponse({"error": "Cliente no válido"}, status=400)

    return JsonResponse({
        "nombre_completo": cliente.nombre_completo or "",
        "dni": cliente.dni_cuit or "",
        "domicilio": cliente.direccion or "",
    })


# ==========================================================
# HISTORIAL DE FINANCIACIÓN (CUENTA CERRADA)
# ==========================================================
@login_required(login_url='ingreso')
def historial_financiacion(request, cuenta_id):
    cuenta = get_object_or_404(
        CuentaCorriente.objects.select_related(
            'cliente',
            'venta',
            'venta__vehiculo'
        ),
        id=cuenta_id,
        estado='cerrada'
    )

    plan = getattr(cuenta, 'plan_pago', None)
    cuotas = plan.cuotas.all().order_by('numero') if plan else []

    return render(
        request,
        'cuentas/historial_financiacion.html',
        {
            'cuenta': cuenta,
            'plan': plan,
            'cuotas': cuotas,
        }
    )