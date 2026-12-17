from django.urls import path

from . import views

app_name = "acreditacion"

urlpatterns = [
    path("", views.consulta, name="consulta"),
    path("consulta/<int:pk>/", views.detalle, name="detalle"),
    path("consulta/<int:pk>/eliminar/", views.eliminar_consulta, name="eliminar"),
    path("historial/", views.historial, name="historial"),
    path("lineas/", views.lineas, name="lineas"),
    path("lineas/nueva/", views.linea_form, name="linea_nueva"),
    path("lineas/<int:pk>/editar/", views.linea_form, name="linea_editar"),
    path("lineas/<int:pk>/activar/", views.linea_toggle, name="linea_toggle"),
]
