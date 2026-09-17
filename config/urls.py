from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from clinic import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("ingresar/", auth_views.LoginView.as_view(template_name="clinic/login.html"), name="login"),
    path("salir/", auth_views.LogoutView.as_view(), name="logout"),
    path("", views.dashboard, name="dashboard"),
    path("pacientes/", views.patients, name="patients"),
    path("pacientes/nuevo/", views.patient_new, name="patient_new"),
    path("pacientes/<int:pk>/", views.patient_edit, name="patient_edit"),
    path("pacientes/<int:pk>/historia/", views.patient_history, name="patient_history"),
    path("pacientes/<int:pk>/historia/antecedentes/", views.patient_history_edit, name="patient_history_edit"),
    path("pacientes/<int:pk>/historia/atenciones/nueva/", views.clinical_entry_new, name="clinical_entry_new"),
    path("pacientes/<int:pk>/historia/atenciones/vista-previa/", views.clinical_entry_preview, name="clinical_entry_preview"),
    path("citas/", views.appointments, name="appointments"),
    path("citas/nueva/", views.appointment_new, name="appointment_new"),
    path("citas/<int:pk>/", views.appointment_edit, name="appointment_edit"),
    path("citas/<int:pk>/reintentar-recordatorio/", views.reminder_retry, name="reminder_retry"),
    path("predicciones/", views.predictions, name="predictions"),
    path("predicciones/entrenar/", views.train_from_history, name="train_from_history"),
    path("predicciones/descargar/", views.predictions_download, name="predictions_download"),
    path("whatsapp/", views.whatsapp_connection, name="whatsapp_connection"),
    path("whatsapp/webhook/", views.whatsapp_webhook, name="whatsapp_webhook"),
]
