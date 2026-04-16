from pathlib import Path
import tempfile

from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.services.barcode_reader import extract_barcodes_from_pdf
from app.services.barcode_reader import extract_barcodes_from_image_bytes


BASE_DIR = Path(__file__).parent
TEMPLATES_DIR = BASE_DIR / "app" / "templates"
STATIC_DIR = BASE_DIR / "app" / "static"

app = FastAPI(title="Lector de Codigos de Barra")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"codes": [], "error": None},
    )


@app.post("/upload", response_class=HTMLResponse)
async def upload_pdf(request: Request, pdf_file: UploadFile = File(...)) -> HTMLResponse:
    if not pdf_file.filename:
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={"codes": [], "error": "No se envio ningun archivo."},
            status_code=400,
        )

    is_pdf = pdf_file.filename.lower().endswith(".pdf") or pdf_file.content_type == "application/pdf"
    if not is_pdf:
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={"codes": [], "error": "El archivo debe ser un PDF."},
            status_code=400,
        )

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
            temp_file.write(await pdf_file.read())
            temp_path = Path(temp_file.name)

        codes = extract_barcodes_from_pdf(temp_path)

        if not codes:
            return templates.TemplateResponse(
                request=request,
                name="index.html",
                context={"codes": [], "error": "No se detectaron codigos de barra en el PDF."},
            )

        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={"codes": codes, "error": None},
        )

    except Exception as exc:
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={"codes": [], "error": f"Error procesando PDF: {exc}"},
            status_code=500,
        )
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)


@app.post("/decode-capture")
async def decode_capture(image_file: UploadFile = File(...)) -> JSONResponse:
    if not image_file.filename:
        return JSONResponse(status_code=400, content={"codes": [], "error": "No se envio ninguna imagen."})

    content_type = image_file.content_type or ""
    is_image = content_type.startswith("image/")
    if not is_image:
        return JSONResponse(status_code=400, content={"codes": [], "error": "El archivo debe ser una imagen."})

    try:
        image_bytes = await image_file.read()
        codes = extract_barcodes_from_image_bytes(
            image_bytes,
            exact_length=50,
            prefer_exact_length=True,
        )
        return JSONResponse(content={"codes": codes, "error": None})
    except Exception as exc:
        return JSONResponse(status_code=500, content={"codes": [], "error": f"Error leyendo captura: {exc}"})

