class KSeFPdfError(Exception):
    """Base exception for the library."""


class UnsupportedDocumentError(KSeFPdfError):
    """Raised when the XML document type is not supported."""


class UnsafeXmlError(KSeFPdfError):
    """Raised when the XML input contains unsafe constructs."""


class FontRegistrationError(KSeFPdfError):
    """Raised when PDF fonts could not be registered."""
