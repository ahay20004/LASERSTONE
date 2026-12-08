"""Bound the local DOCX snapshot before passing it to document processing."""

from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile

MAX_DOCUMENT = 20_000_000
MAX_EXPANDED_DOCUMENT = 100_000_000


def read_docx_snapshot(path):
    if isinstance(path, bytes):
        data = path
    else:
        with Path(path).open('rb') as stream:
            data = stream.read(MAX_DOCUMENT + 1)
    if not data or len(data) > MAX_DOCUMENT:
        raise ValueError('Select a DOCX within the local document size limit')
    try:
        with ZipFile(BytesIO(data)) as package:
            members = package.infolist()
            names = {part.filename for part in members}
            if (len(names) != len(members) or 'word/document.xml' not in names
                    or sum(part.file_size for part in members) > MAX_EXPANDED_DOCUMENT):
                raise ValueError('DOCX package is incomplete or exceeds expansion limits')
    except BadZipFile as error:
        raise ValueError('Invalid DOCX container') from error
    return data
