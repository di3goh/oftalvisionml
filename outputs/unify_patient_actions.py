from pathlib import Path
p=Path('templates/clinic/patients.html')
s=p.read_text(encoding='utf-8').replace('class="flex flex-wrap gap-3"', 'class="queue-actions"')
s=s.replace('class="text-link"', 'class="button secondary compact"')
s=s.replace('>Historia clínica →</a>', '>Historia clínica</a>').replace('>Programar cita →</a>', '>Programar cita</a>')
s=s.replace('class="button secondary compact" href="{% url \'patient_edit\'', 'class="button tertiary compact" href="{% url \'patient_edit\'')
s=s.replace('>＋ Nuevo paciente</a>', '><svg aria-hidden="true"><use href="#icon-plus"/></svg> Nuevo paciente</a>')
p.write_text(s,encoding='utf-8')
