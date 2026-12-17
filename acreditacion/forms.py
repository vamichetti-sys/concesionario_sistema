from django import forms

from clientes.models import Cliente

from .bcra import validar_cuil
from .models import ConsultaCrediticia, LineaCredito


class ConsultaForm(forms.Form):
    cuil = forms.CharField(
        label="CUIL / CUIT",
        max_length=20,
        widget=forms.TextInput(attrs={
            "class": "form-control", "placeholder": "20-12345678-9",
            "inputmode": "numeric", "autocomplete": "off",
        }),
    )
    cliente = forms.ModelChoiceField(
        queryset=Cliente.objects.none(), required=False, label="Cliente (opcional)",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    tipo_vehiculo = forms.ChoiceField(
        label="Vehículo", required=False,
        choices=[("", "Cualquiera"), ("0km", "0km"), ("usado", "Usado")],
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    anio_vehiculo = forms.IntegerField(
        label="Año del vehículo", required=False, min_value=1950, max_value=2100,
        widget=forms.NumberInput(attrs={"class": "form-control", "placeholder": "Ej: 2018"}),
    )
    autorizada = forms.BooleanField(
        label="El cliente autorizó la consulta", required=True,
        error_messages={"required": "Para consultar al BCRA el cliente tiene que haber autorizado la consulta."},
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["cliente"].queryset = Cliente.objects.filter(activo=True).order_by("nombre_completo")

    def clean_cuil(self):
        try:
            return validar_cuil(self.cleaned_data["cuil"])
        except ValueError as e:
            raise forms.ValidationError(str(e))


class EleccionLineaForm(forms.ModelForm):
    class Meta:
        model = ConsultaCrediticia
        fields = ["cliente", "linea_elegida", "notas"]
        widgets = {
            "cliente": forms.Select(attrs={"class": "form-select"}),
            "linea_elegida": forms.Select(attrs={"class": "form-select"}),
            "notas": forms.Textarea(attrs={"class": "form-control", "rows": 2, "placeholder": "Notas de la consulta..."}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["cliente"].queryset = Cliente.objects.filter(activo=True).order_by("nombre_completo")
        self.fields["linea_elegida"].queryset = LineaCredito.objects.filter(activa=True)
        self.fields["linea_elegida"].label = "Línea elegida"


class LineaCreditoForm(forms.ModelForm):
    class Meta:
        model = LineaCredito
        fields = [
            "entidad", "nombre", "tipo", "tasa_tipo", "anio_minimo", "monto_maximo",
            "cuotas", "tna", "quebranto", "gastos_administrativos",
            "cotizador_url", "vigente_hasta", "activa", "notas",
        ]
        widgets = {
            "entidad": forms.TextInput(attrs={"class": "form-control", "placeholder": "Ej: Banco Provincia, ICBC, Fiat/FCA"}),
            "nombre": forms.TextInput(attrs={"class": "form-control", "placeholder": "Ej: Prendario usados tasa fija"}),
            "tipo": forms.Select(attrs={"class": "form-select"}),
            "tasa_tipo": forms.Select(attrs={"class": "form-select"}),
            "anio_minimo": forms.NumberInput(attrs={"class": "form-control", "placeholder": "Ej: 2012"}),
            "monto_maximo": forms.NumberInput(attrs={"class": "form-control", "step": "1", "placeholder": "Ej: 20000000"}),
            "cuotas": forms.TextInput(attrs={"class": "form-control", "placeholder": "Ej: 12, 18, 24"}),
            "tna": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "quebranto": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "gastos_administrativos": forms.NumberInput(attrs={"class": "form-control", "step": "1"}),
            "cotizador_url": forms.URLInput(attrs={"class": "form-control", "placeholder": "https://..."}),
            "vigente_hasta": forms.DateInput(format="%Y-%m-%d", attrs={"class": "form-control", "type": "date"}),
            "activa": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "notas": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }
