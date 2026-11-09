from pathlib import Path
p=Path('templates/clinic/form.html')
s=p.read_text(encoding='utf-8')
s=s.replace('      <div class="field {% if field.errors %}', '''      {% if field.name == 'whatsapp_opt_in' %}
      <div class="field consent-field {% if field.errors %}has-error{% endif %}"><label for="{{ field.id_for_label }}">{{ field }}<span><strong>El paciente autorizó recordatorios por WhatsApp</strong><small>Marca esta opción solo si dio su autorización. Puedes registrar al paciente sin activarla.</small></span></label>{% if field.errors %}<div class="field-error" id="{{ field.auto_id }}_error" role="alert">{{ field.errors|striptags }}</div>{% endif %}</div>
      {% else %}<div class="field {% if field.errors %}''')
s=s.replace('    </div>{% endif %}{% endfor %}', '    </div>{% endif %}{% endif %}{% endfor %}')
p.write_text(s,encoding='utf-8')
