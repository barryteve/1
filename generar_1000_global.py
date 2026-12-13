from pathlib import Path
from datetime import datetime
import urllib.parse
import unicodedata
import json
import re
from bs4 import BeautifulSoup
from patchright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
ARCHIVO_1000 = BASE_DIR / "1000"
ARCHIVO_UNIFICADA = BASE_DIR / "1000_UNIFICADA"
CARPETA_ANTIGUAS_BASE = BASE_DIR / "antiguas"
CARPETA_ANTIGUAS_UNIFICADA = CARPETA_ANTIGUAS_BASE / "1000_UNIFICADA"
CHANGELOG_FILE = BASE_DIR / "CHANGELOG_1000.md"
GRUPO_POR_DEFECTO = "GENERAL"

IMAGEN_CARPETA = "https://www.softzone.es/app/uploads-softzone.es/2020/07/ace-stream.jpg"
RAW_BASE_REPO = "https://raw.githubusercontent.com/barryteve/1/main"
BASE_MYLINKPASTE = "https://test.bytokyo.dpdns.org"

LISTAS_CONFIG = [
    {"id": "1001", "nombre": "Elcano", "code": "681fc74c1833d17ffd9a9c59"},
    {"id": "1002", "nombre": "Mamandurrias", "code": "682cb7103451b27a40bc9aa2"},
    {"id": "1003", "nombre": "Shickat", "code": "68769ab93451b27a40bc9f6b"},
    {"id": "1004", "nombre": "Ordóñez", "code": "694a9cd6d05ee80b5cd7eb19"},
    {"id": "1005", "nombre": "Nanostreams", "code": "68a975d43451b27a40bca0b3"},
    {"id": "1006", "nombre": "Euphorbia", "code": "6983264cd05ee80b5cd83776"},
    {"id": "1008", "nombre": "Matteo", "code": "68b1dfe33451b27a40bca11d"},
    {"id": "1009", "nombre": "LucasTokyo Unificado", "code": "695d5309d05ee80b5cd7efad"},
    {"id": "1010", "nombre": "Euphorbia Champion", "code": "6a9fd362fa2693a3a8f5dcfd"},
    {"id": "1011", "nombre": "Euphorbia F1", "code": "6aa3c781fa2693a3a8f5de17"},
    {"id": "1012", "nombre": "Euphorbia MotoGP", "code": "6aa3b0eefa2693a3a8f5de10"},
]

PAISES_EUROPA = {
    "AL", "AD", "AT", "BE", "BA", "BG", "HR", "CY", "CZ", "DK", "EE", "FI",
    "FR", "DE", "GR", "HU", "IS", "IE", "IT", "XK", "LV", "LI", "LT", "LU",
    "MT", "MD", "MC", "ME", "NL", "MK", "NO", "PL", "PT", "RO", "SM", "RS",
    "SK", "SI", "SE", "CH", "UA", "GB", "UK", "VA",
}

CANALES_CANONICOS = [
    (r"\bDAZN\s*LALIGA\b", "DAZN LaLiga"),
    (r"\bDAZN\s*F1\b|\bDAZN\s*FORMULA\s*1\b", "DAZN F1"),
    (r"\bDAZN\s*MOTOGP\b|\bDAZN\s*MOTO\s*GP\b", "DAZN MotoGP"),
    (r"\bDAZN\s*BALONCESTO\b|\bDAZN\s*BASKET\b", "DAZN Baloncesto"),
    (r"\bLALIGA\s*HYPERMOTION\b|\bLIGA\s*HYPERMOTION\b|\bLALIGA\s*TV\s*HYPERMOTION\b|\bLALIGA\s*HYPER\b", "LaLiga Hypermotion"),
    (r"\bPRIMERA\s*FEDERACION\b|\bPRIMERA\s*FEDERACIÓN\b|\bRFEF\s*TV\b|\b1RFEF\b", "Primera Federación"),
    (r"\bLIGA\s*DE\s*CAMPEONES\b|\bM\+?\s*LIGA\s*DE\s*CAMPEONES\b|\bM\.?\s*LIGA\s*DE\s*CAMP(?:EONES)?\b", "M+ Liga de Campeones"),
    (r"\bM\+?\s*LALIGA\b|\bM\.?\s*LALIGA\b|\bMOVISTAR\s*LA\s*LIGA\b", "M+ LaLiga"),
    (r"\bM\+?\s*DEPORTES\b|\bM\.?\s*DEPORTES\b|\bMOVISTAR\s*DEPORTES\b", "M+ Deportes"),
    (r"\bM\+?\s*BALONCESTO\b|\bM\.?\s*BALONCESTO\b|\bMOVISTAR\s*BALONCESTO\b", "M+ Baloncesto"),
    (r"\bM\+?\s*VAMOS\b|\bMOVISTAR\s*VAMOS\b|\bVAMOS\b", "M+ Vamos"),
    (r"\bM\+?\s*GOLF\b|\bMOVISTAR\s*GOLF\b|\bGOLF\b", "M+ Golf"),
    (r"\bM\+?\s*ESTRENOS\b|\bMOVISTAR\s*ESTRENOS\b", "M+ Estrenos"),
    (r"\bM\+?\s*ACCION\b|\bMOVISTAR\s*ACCION\b", "M+ Acción"),
    (r"\bM\+?\s*COMEDIA\b|\bMOVISTAR\s*COMEDIA\b|\bMOVISTAR\s*CINE\s*COMEDIA\b", "M+ Comedia"),
    (r"\bM\+?\s*DRAMA\b|\bMOVISTAR\s*DRAMA\b", "M+ Drama"),
    (r"\bM\+?\s*DOCUMENTALES\b|\bMOVISTAR\s*DOCUMENTALES\b", "M+ Documentales"),
    (r"\bM\+?\s*ORIGINALES\b|\bMOVISTAR\s*ORIGINALES\b", "M+ Originales"),
    (r"\bM\+?\s*HITS\b|\bMOVISTAR\s*HITS\b|\bMOVISTAR\s*CINE\s*HITS\b", "M+ Hits"),
    (r"\bM\+?\s*INDIE\b|\bMOVISTAR\s*INDIE\b", "M+ Indie"),
    (r"\bM\+?\s*CLASICOS\b|\bMOVISTAR\s*CLASICOS\b", "M+ Clásicos"),
    (r"\bM\+?\s*0\b|\bMOVISTAR\s*PLUS\b|\bMOVISTAR\s*PLUS\+", "Movistar Plus+"),
    (r"\bEUROSPORT\s*1\b", "Eurosport 1"),
    (r"\bEUROSPORT\s*2\b", "Eurosport 2"),
    (r"\bTELEDEPORTE\b|\bTDP\b", "Teledeporte"),
    (r"\bREAL\s*MADRID\s*TV\b", "Real Madrid TV"),
    (r"\bESPORT\s*3\b|\bESPORT3\b", "Esport3"),
    (r"\bLA\s*1\b|\bLA\s*1\s*TVE\b", "La 1"),
    (r"\bLA\s*2\b", "La 2"),
    (r"\bANTENA\s*3\b", "Antena 3"),
    (r"\bCUATRO\b", "Cuatro"),
    (r"\bTELECINCO\b", "Telecinco"),
    (r"\bLA\s*SEXTA\b|\bLASEXTA\b", "La Sexta"),
    (r"\b24\s*HORAS\b|\b24H\b", "24 Horas"),
    (r"\bA\s*PUNT\b", "À Punt"),
    (r"\bTENNIS\s*CHANNEL\b", "Tennis Channel"),
    (r"\bUFC\s*FIGHT\s*PASS\b", "UFC Fight Pass"),
    (r"\bNBA\s*LEAGUE\s*PASS\b", "NBA League Pass"),
]

CLAVES_NOMBRE_CANAL = (
    "name", "title", "canal", "channel", "channel_name", "channelName",
    "nombre", "label", "text", "display_name", "displayName", "tvg_name", "tvg-name"
)

CLAVES_URL_HASH = (
    "url", "hash", "acestream", "acestream_id", "acestreamId",
    "link", "href", "src", "stream", "stream_url", "streamUrl", "value", "id"
)

CLAVES_CATEGORIA = (
    "category", "categoria", "group", "group_title", "group-title",
    "groupTitle", "section", "seccion", "folder", "carpeta"
)

CLAVES_CONTENEDOR = {
    "data", "result", "results", "paste", "content", "payload", "body",
    "versions", "items", "channels", "groups", "categories", "streams", "list",
    "links", "entries", "records"
}


def _resolver_archivo_logos() -> Path:
    for candidato in ("logos.json", "LOGOS.JSON", "Logos.json"):
        ruta = BASE_DIR / candidato
        if ruta.exists():
            return ruta
    return BASE_DIR / "LOGOS.JSON"


LOGOS_
