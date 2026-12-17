import datetime, io, os, re, tempfile, zipfile
from flask import Flask, render_template, request, send_file
from drawing import analyse, write_dxf, write_pdf, scale_for, scale_text

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024

@app.get("/")
def index():
    return render_template("index.html")

@app.post("/convert")
def convert():
    f = request.files.get("step")
    if not f or not f.filename.lower().endswith((".stp", ".step")):
        return "Bitte eine .stp- oder .step-Datei wählen.", 400
    stem = os.path.splitext(os.path.basename(f.filename))[0]
    stem = re.split(r"_+EN[ _]?AW", stem)[0]  # Werkstoff aus dem Dateinamen entfernen
    keys = ("bauvorhaben", "auftrag", "zeichner", "los", "zuordnung", "oberflaeche", "material", "nummer")
    data = {k: request.form.get(k, "").strip()[:60] for k in keys}
    data["nummer"] = data["nummer"] or re.sub("_+", " ", stem.replace("__SC", ", SC"))
    data["oberflaeche"] = data["oberflaeche"] or "offen"
    data["datum"] = f"{datetime.date.today():%d.%m.%y}"
    name = re.sub(r"[^\w ,.-]", "_", data["nummer"])
    with tempfile.TemporaryDirectory() as tmp:
        src, pdf, dxf = (os.path.join(tmp, n) for n in ("in.stp", "out.pdf", "out.dxf"))
        f.save(src)
        try:
            views, hole_list, size = analyse(src)
            main = next(iter(views))
            data["massstab"] = scale_text(scale_for(main, *views[main][1:]))
            write_pdf(views, hole_list, size, data, pdf)
            write_dxf(views, data, dxf)
        except Exception:
            app.logger.exception("Konvertierung fehlgeschlagen")
            return "Die Datei konnte nicht verarbeitet werden. Details stehen im Server-Log.", 422
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(pdf, name + ".pdf")
            z.write(dxf, name + ".dxf")
    buf.seek(0)
    return send_file(buf, mimetype="application/zip", as_attachment=True, download_name=name + ".zip")

if __name__ == "__main__":
    app.run(debug=True)
