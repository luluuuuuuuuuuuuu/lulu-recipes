from pathlib import Path
from base64 import b64encode

def theme():
    root = Path(__file__).parent
    css = (root/'farm.css').read_text()
    for name, filename, mime in (
        ('animals', 'pantry-animals.png', 'image/png'),
        ('scroll', 'parchment.png', 'image/png'),
        ('cat', 'curled-cat.png', 'image/png'),
        ('starfruit', 'starfruit.png', 'image/png'),
        ('sprout', 'sprout.png', 'image/png'),
        ('valley', '星露谷.jpg', 'image/jpeg'),
        ('wood', 'wood.webp', 'image/webp'),
        ('pets', 'pets.webp', 'image/webp'),
    ):
        data = b64encode((root / 'assets' / filename).read_bytes()).decode()
        css = css.replace(f'@{name}@', f'url(data:{mime};base64,{data})')
    return '<style>'+css+'</style>'
