"""The app icon: a pale coffee bag with three tasting-note lines on a blue disc. Drawn here so that
the APK and the hosted page use the same picture."""
import io
from PIL import Image, ImageDraw

# ---------- icon: the app's own drawn bag, pale, on a bag-blue disc ----------
def icon(size=192, full=False):
    s = 768; im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if full: d.rectangle((0, 0, s, s), fill='#5676ae')          # maskable: the launcher crops it to its own shape
    else: d.ellipse((30, 30, s - 30, s - 30), fill='#5676ae')
    y = -20
    d.polygon([(280, 262 + y), (488, 262 + y), (502, 600 + y), (266, 600 + y)], fill='#eef0f6')     # body
    d.polygon([(462, 262 + y), (488, 262 + y), (502, 600 + y), (480, 600 + y)], fill='#dfe3ee')     # shaded side
    d.rectangle((274, 206 + y, 494, 262 + y), fill='#f9fafc')                                        # folded top
    d.rectangle((280, 262 + y, 488, 269 + y), fill='#d5dae7')                                        # shadow under the fold
    d.rounded_rectangle((258, 224 + y, 510, 244 + y), radius=5, fill='#33486f')                      # closure
    d.ellipse((371, 306 + y, 397, 332 + y), fill='#d0d6e4')                                          # valve
    for ly, w, c in ((392, 150, '#5a3626'), (444, 104, '#e8892f'), (496, 126, '#b98450')):          # three tasting notes
        d.rounded_rectangle((306, ly + y, 306 + w, ly + 26 + y), radius=13, fill=c)
    b = io.BytesIO(); im.resize((size, size), Image.LANCZOS).save(b, 'PNG'); return b.getvalue()
