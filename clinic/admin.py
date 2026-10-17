from django.contrib import admin
from .models import Appointment, Patient

@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ("full_name", "dni", "computed_age", "phone", "whatsapp_opt_in")
    search_fields = ("full_name", "dni", "phone")

    @admin.display(description="Edad")
    def computed_age(self, obj):
        return obj.current_age

@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("patient", "starts_at", "status", "reminder_sent_at")
    list_filter = ("status", "starts_at")
    search_fields = ("patient__full_name",)
