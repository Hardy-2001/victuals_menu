import io
import qrcode
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.moduledrawers.pil import RoundedModuleDrawer
from qrcode.image.styles.colormasks import SolidFillColorMask
from django.http import HttpResponse
from django.shortcuts import render


def hex_to_rgb(hex_color):
    """Converts '#123524' to (18, 53, 36) safely"""
    hex_color = hex_color.lstrip('#')
    if len(hex_color) != 6:
        return (15, 23, 42)
    try:
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    except ValueError:
        return (15, 23, 42)


def qr_studio_home_view(request, slug=None):
    """📱 Corex Subdomain QR Code Generator & Live Camera Scanner Studio"""
    prefill_url = request.GET.get('url', 'https://corex.ng').strip()[:300]
    return render(request, 'qr_generator/qr_studio.html', {
        'prefill_url': prefill_url,
    })


def generate_qr_png_view(request, slug=None):
    """🖼️ Streams a crisp, high-resolution rounded QR code PNG for preview or flyer download"""
    target_url = request.GET.get('url', 'https://corex.ng').strip()[:300]
    if not target_url:
        target_url = 'https://corex.ng'

    # Ensure URL has https:// if user only typed 'greenharvest.corex.ng'
    if not target_url.startswith(('http://', 'https://')):
        target_url = 'https://' + target_url

    fg_hex = request.GET.get('color', '#0f172a').strip()
    fg_rgb = hex_to_rgb(fg_hex)

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=14,
        border=2,
    )
    qr.add_data(target_url)
    qr.make(fit=True)

    img = qr.make_image(
        image_factory=StyledPilImage,
        module_drawer=RoundedModuleDrawer(),
        color_mask=SolidFillColorMask(back_color=(255, 255, 255), front_color=fg_rgb)
    )

    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)

    response = HttpResponse(buffer.getvalue(), content_type='image/png')
    if request.GET.get('download') == '1':
        clean_name = target_url.replace('https://', '').replace('http://', '').split('/')[0].replace('.', '_')
        response['Content-Disposition'] = f'attachment; filename="{clean_name}_qr.png"'
    return response
