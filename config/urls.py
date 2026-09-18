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
    path("historias-clinicas/", views.clinical_histories, name="clinical_histories"),
    path("pacientes/nuevo/", views.patient_new, name="patient_new"),
    path("pacientes/<int:pk>/", views.patient_edit, name="patient_edit"),
    path("pacientes/<int:pk>/historia/", views.patient_history, name="patient_history"),
    path("pacientes/<int:pk>/historia/antecedentes/", views.patient_history_edit, name="patient_history_edit"),
    path("pacientes/<int:pk>/historia/atenciones/nueva/", views.clinical_entry_new, name="clinical_entry_new"),
    path("pacientes/<int:pk>/historia/atenciones/vista-previa/", views.clinical_entry_preview, name="clinical_entry_preview"),
    path("citas/", views.appointments, name="appointments"),
    path("citas/nueva/", views.appointment_new, name="appointment_new"),
    path("citas/<int:pk>/", views.appointment_edit, name="appointment_edit"),
    path("citas/<int:pk>/documentos-clinicos/", views.clinical_documents, name="clinical_documents"),
    path("documentos-clinicos/<int:pk>/pdf/", views.clinical_document_download, name="clinical_document_download"),
    path("documentos-clinicos/<int:pk>/enviar-a-impresiones/", views.clinical_document_send_to_print, name="clinical_document_send_to_print"),
    path("citas/<int:pk>/reintentar-recordatorio/", views.reminder_retry, name="reminder_retry"),
    path("impresiones/", views.print_queue, name="print_queue"),
    path("impresiones/nueva/", views.print_job_new, name="print_job_new"),
    path("impresiones/<int:pk>/archivo/", views.print_job_download, name="print_job_download"),
    path("impresiones/<int:pk>/accion/", views.print_job_action, name="print_job_action"),
    path("facturacion/", views.revenue_entries, name="revenue_entries"),
    path("facturacion/nuevo/", views.revenue_entry_new, name="revenue_entry_new"),
    path("actividades/", views.activity_logs, name="activity_logs"),
    path("predicciones/", views.predictions, name="predictions"),
    path("predicciones/entrenar/", views.train_from_history, name="train_from_history"),
    path("predicciones/descargar/", views.predictions_download, name="predictions_download"),
    path("whatsapp/", views.whatsapp_connection, name="whatsapp_connection"),
    path("whatsapp/webhook/", views.whatsapp_webhook, name="whatsapp_webhook"),
]
