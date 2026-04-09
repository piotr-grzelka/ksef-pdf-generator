from __future__ import annotations

from dataclasses import dataclass

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from .exceptions import FontRegistrationError


@dataclass(frozen=True)
class FontFamily:
    regular: str
    bold: str
    italic: str
    bold_italic: str


ROBOTO_FAMILY_NAME = "Roboto"


def register_roboto() -> FontFamily:
    try:
        import font_roboto
    except ImportError as exc:
        raise FontRegistrationError(
            "Package 'font-roboto' is required to generate PDFs with Polish characters."
        ) from exc

    font_map = {
        ROBOTO_FAMILY_NAME: font_roboto.Roboto,
        "Roboto-Medium": font_roboto.RobotoMedium,
        "Roboto-Italic": font_roboto.RobotoItalic,
        "Roboto-MediumItalic": font_roboto.RobotoMediumItalic,
    }

    for font_name, font_path in font_map.items():
        if font_name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(font_name, font_path))

    pdfmetrics.registerFontFamily(
        ROBOTO_FAMILY_NAME,
        normal=ROBOTO_FAMILY_NAME,
        bold="Roboto-Medium",
        italic="Roboto-Italic",
        boldItalic="Roboto-MediumItalic",
    )

    return FontFamily(
        regular=ROBOTO_FAMILY_NAME,
        bold="Roboto-Medium",
        italic="Roboto-Italic",
        bold_italic="Roboto-MediumItalic",
    )
