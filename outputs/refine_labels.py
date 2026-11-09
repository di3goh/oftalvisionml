from pathlib import Path
import re
for p in Path('templates/clinic').glob('*.html'):
    s = p.read_text(encoding='utf-8')
    s = s.replace('<span class="eyebrow green">CÓMO RESERVA UNA CITA</span>', '<h2>Cómo reservar una cita</h2>')
    s = s.replace('<span class="eyebrow green">ÚLTIMA CONSULTA REGISTRADA</span>', '<h2>Consulta anterior</h2>')
    s = s.replace('<span class="eyebrow">ESTADO DEL MODELO</span>', '<h2>Estado del modelo</h2>')
    s = re.sub(r'<span class="eyebrow green">[^<{}]*</span>', '', s)
    p.write_text(s, encoding='utf-8')
