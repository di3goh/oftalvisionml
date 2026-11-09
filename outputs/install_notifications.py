from pathlib import Path
p=Path('templates/clinic/base.html')
s=p.read_text(encoding='utf-8')
s=s.replace('<a class="top-icon" href="{% url \'appointments\' %}" aria-label="Ver citas"><svg><use href="#icon-bell"/></svg></a>', "{% include 'clinic/_notifications.html' %}")
p.write_text(s,encoding='utf-8')
