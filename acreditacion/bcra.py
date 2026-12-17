"""
Consulta a la API pública del BCRA – Central de Deudores.

  GET https://api.bcra.gob.ar/centraldedeudores/v1.0/Deudas/{cuil}
  GET https://api.bcra.gob.ar/centraldedeudores/v1.0/Deudas/ChequesRechazados/{cuil}

Un 404 significa "no hay datos registrados" (no es un error).
Los montos de deudas vienen informados EN MILES DE PESOS.
"""
import json
import re
import socket
import urllib.error
import urllib.request

BASE_URL = "https://api.bcra.gob.ar/centraldedeudores/v1.0"
TIMEOUT = 15  # segundos por pedido


class ErrorBCRA(Exception):
    """Falla de comunicación con el BCRA, con un mensaje claro para el usuario."""


# ============================================================
# CUIL
# ============================================================
def limpiar_cuil(valor):
    return re.sub(r"\D", "", valor or "")


def validar_cuil(valor):
    """Devuelve el CUIL limpio (11 dígitos) o lanza ValueError con el motivo."""
    cuil = limpiar_cuil(valor)
    if len(cuil) != 11:
        raise ValueError("El CUIL debe tener 11 dígitos.")
    pesos = [5, 4, 3, 2, 7, 6, 5, 4, 3, 2]
    suma = sum(int(d) * p for d, p in zip(cuil[:10], pesos))
    dv = 11 - (suma % 11)
    if dv == 11:
        dv = 0
    if dv == 10 or dv != int(cuil[10]):
        raise ValueError("El CUIL no es válido (el dígito verificador no coincide).")
    return cuil


def enmascarar_cuil(cuil):
    """20-12345678-9 -> **-****5678-9 (solo se ven los últimos dígitos)."""
    c = limpiar_cuil(cuil)
    if len(c) != 11:
        return "***"
    return f"**-****{c[6:10]}-{c[10]}"


def formatear_cuil(cuil):
    c = limpiar_cuil(cuil)
    return f"{c[:2]}-{c[2:10]}-{c[10]}" if len(c) == 11 else cuil


# ============================================================
# PEDIDOS HTTP
# ============================================================
def _get(path):
    """Devuelve el dict 'results' o None si el BCRA responde 404 (sin datos)."""
    req = urllib.request.Request(
        f"{BASE_URL}/{path}",
        headers={"Accept": "application/json", "User-Agent": "concesionario/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("results")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        if e.code == 400:
            raise ErrorBCRA("El BCRA rechazó el CUIL ingresado. Revisá que sea correcto.")
        if e.code == 429:
            raise ErrorBCRA("El BCRA está limitando las consultas. Esperá un minuto y probá de nuevo.")
        raise ErrorBCRA(f"El servicio del BCRA respondió con un error ({e.code}). Probá de nuevo en unos minutos.")
    except (socket.timeout, TimeoutError):
        raise ErrorBCRA("El BCRA tardó demasiado en responder. Probá de nuevo en unos minutos.")
    except urllib.error.URLError as e:
        if isinstance(getattr(e, "reason", None), (socket.timeout, TimeoutError)):
            raise ErrorBCRA("El BCRA tardó demasiado en responder. Probá de nuevo en unos minutos.")
        raise ErrorBCRA("No se pudo conectar con el BCRA. Revisá la conexión o probá más tarde.")
    except (ValueError, UnicodeDecodeError):
        raise ErrorBCRA("El BCRA devolvió una respuesta que no se pudo leer. Probá de nuevo más tarde.")


def consultar(cuil):
    """Consulta deudas y cheques rechazados. Lanza ErrorBCRA si algo falla."""
    deudas = _get(f"Deudas/{cuil}")
    cheques = _get(f"Deudas/ChequesRechazados/{cuil}")
    return {"deudas": deudas, "cheques": cheques}


# ============================================================
# INTERPRETACIÓN
# ============================================================
SITUACIONES = {
    0: "Sin deuda",
    1: "Normal",
    2: "Riesgo bajo / seguimiento especial",
    3: "Riesgo medio / con problemas",
    4: "Riesgo alto / insolvencia",
    5: "Irrecuperable",
    6: "Irrecuperable por disposición técnica",
}


def entidades_ultimo_periodo(resultado):
    """Filas por entidad del período más reciente informado."""
    deudas = (resultado or {}).get("deudas") or {}
    periodos = deudas.get("periodos") or []
    if not periodos:
        return None, []
    ultimo = max(periodos, key=lambda p: str(p.get("periodo", "")))
    filas = []
    for e in ultimo.get("entidades") or []:
        sit = e.get("situacion") or 0
        filas.append({
            "entidad": e.get("entidad", ""),
            "situacion": sit,
            "situacion_texto": SITUACIONES.get(sit, ""),
            # El BCRA informa en miles de pesos
            "monto": (e.get("monto") or 0) * 1000,
            "dias_atraso": e.get("diasAtrasoPago") or 0,
            "proceso_judicial": bool(e.get("procesoJud") or e.get("situacionJuridica")),
            "refinanciaciones": bool(e.get("refinanciaciones")),
        })
    filas.sort(key=lambda f: (-f["situacion"], -f["monto"]))
    periodo = str(ultimo.get("periodo", ""))
    if len(periodo) == 6:
        periodo = f"{periodo[4:]}/{periodo[:4]}"
    return periodo, filas


def cheques_rechazados(resultado):
    """Lista plana de cheques rechazados con su estado de pago."""
    cheques = (resultado or {}).get("cheques") or {}
    filas = []
    for causal in cheques.get("causales") or []:
        for ent in causal.get("entidades") or []:
            for d in ent.get("detalle") or []:
                filas.append({
                    "causal": causal.get("causal", ""),
                    "entidad": ent.get("entidad", ""),
                    "nro": d.get("nroCheque"),
                    "fecha_rechazo": d.get("fechaRechazo"),
                    "monto": d.get("monto") or 0,
                    "fecha_pago": d.get("fechaPago"),
                    "pagado": bool(d.get("fechaPago")),
                })
    return filas


def calcular_semaforo(resultado):
    """
    VERDE    peor situación 1 (o sin deudas) y ningún cheque rechazado.
    AMARILLO peor situación 2 (o cheques rechazados ya pagados).
    ROJO     situación 3 o más, o cheques rechazados sin pagar.
    Devuelve (semaforo, peor_situacion).
    """
    _, filas = entidades_ultimo_periodo(resultado)
    peor = max((f["situacion"] for f in filas), default=0)
    cheques = cheques_rechazados(resultado)
    impagos = any(not c["pagado"] for c in cheques)

    if peor >= 3 or impagos:
        return "rojo", peor
    if peor == 2 or cheques:
        return "amarillo", peor
    return "verde", peor
