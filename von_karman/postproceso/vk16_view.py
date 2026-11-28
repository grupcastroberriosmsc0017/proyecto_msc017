"""Presentación interactiva reutilizable desde los cuadernos VK16."""
import json
from pathlib import Path
from uuid import uuid4

from IPython.display import HTML

here = Path(__file__).resolve().parent
JS = (here / "vk16_view.js").read_text()
CSS = (here / "vk16_view.css").read_text()

def display_view(spec):
    """Renderiza una especificación local sin dependencias web externas."""
    uid = f"vk-{uuid4().hex}"
    content = json.dumps(spec, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    content = content.replace("<", "\\u003c")
    html = (
        f'<style>{CSS}</style><section id="{uid}" class="vk-view">'
        'Vista interactiva disponible al habilitar el contenido de este cuaderno.'
        f'</section><script>{JS}("{uid}",{content});</script>'
    )
    return HTML(html)
