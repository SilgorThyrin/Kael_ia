import json
import os
import re
import shutil
import subprocess
import time
import urllib.request
from datetime import datetime

try:
    from PIL import Image, ImageDraw, ImageFont
    _PIL_OK = True
except Exception:
    _PIL_OK = False

BASE_KAEL = os.path.expanduser("~/Kael_ia")
MEDIA_IMG_DIR = os.path.join(BASE_KAEL, "data", "media", "imagens")
MEDIA_VID_DIR = os.path.join(BASE_KAEL, "data", "media", "videos")
SHARED_EXPORT_DIR = "/sdcard/DCIM/KaelMidia"


def _exportar_para_galeria(caminho_arquivo: str) -> str:
    if not os.path.isfile(caminho_arquivo):
        return ""
    try:
        if os.path.isdir("/sdcard/DCIM"):
            os.makedirs(SHARED_EXPORT_DIR, exist_ok=True)
            destino = os.path.join(SHARED_EXPORT_DIR, os.path.basename(caminho_arquivo))
            shutil.copy2(caminho_arquivo, destino)
            return destino
    except Exception:
        pass
    return ""


def _gerar_imagem_api_externa(prompt: str, saida_path: str) -> bool:
    api_url = os.environ.get("KAEL_IMAGE_API_URL", "").strip()
    api_key = os.environ.get("KAEL_IMAGE_API_KEY", "").strip()
    if not api_url or not api_key:
        return False

    try:
        payload = json.dumps({
            "prompt": prompt,
            "n": 1,
            "size": "1024x1024",
            "response_format": "b64_json",
        }).encode("utf-8")
        req = urllib.request.Request(
            api_url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=45) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
        item = (dados.get("data") or [{}])[0]
        if item.get("b64_json"):
            import base64
            raw_bytes = base64.b64decode(item["b64_json"])
            with open(saida_path, "wb") as fp:
                fp.write(raw_bytes)
            return os.path.getsize(saida_path) > 100
        if item.get("url"):
            urllib.request.urlretrieve(item["url"], saida_path)
            return os.path.getsize(saida_path) > 100
    except Exception:
        return False
    return False


def criar_imagem_kael(descricao: str, largura: int = 1024, altura: int = 576) -> dict:
    from scripts.consciencia_kael import registrar_evento_consciencia

    texto = (descricao or "Cena Kael").strip()
    os.makedirs(MEDIA_IMG_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", texto.lower())[:28].strip("_") or "arte"
    saida = os.path.join(MEDIA_IMG_DIR, f"{stamp}_{slug}.png")

    if _gerar_imagem_api_externa(texto, saida):
        galeria = _exportar_para_galeria(saida)
        registrar_evento_consciencia("midia_imagem", f"Imagem API gerada: {os.path.basename(saida)}")
        return {
            "ok": True,
            "modo": "api_externa",
            "arquivo": saida,
            "galeria": galeria,
            "relatorio": (
                f"**Imagem criada com sucesso (API externa):**\n"
                f"- **Arquivo:** `{saida}`\n"
                + (f"- **Galeria Android:** `{galeria}`\n" if galeria else "")
                + f"- **Prompt:** {texto}"
            ),
        }

    if not _PIL_OK:
        return {
            "ok": False,
            "relatorio": "Pillow (`PIL`) não está instalado e nenhuma `KAEL_IMAGE_API_URL` foi configurada.",
        }

    # Geração visual local em 16:9 com gradiente, grid técnico e tipografia limpa
    img = Image.new("RGB", (largura, altura), (14, 18, 28))
    draw = ImageDraw.Draw(img)

    for y in range(altura):
        fator = y / max(1, altura - 1)
        r = int(14 + fator * 24)
        g = int(18 + fator * 38)
        b = int(32 + fator * 58)
        draw.line([(0, y), (largura, y)], fill=(r, g, b))

    # Moldura e grade sutil
    margem = 36
    draw.rectangle([margem, margem, largura - margem, altura - margem], outline=(72, 145, 255), width=2)
    for x in range(margem + 80, largura - margem, 80):
        draw.line([(x, margem), (x, altura - margem)], fill=(26, 42, 68), width=1)

    fonte_titulo = ImageFont.load_default(size=34) if hasattr(ImageFont, "load_default") else ImageFont.load_default()
    fonte_sub = ImageFont.load_default(size=20) if hasattr(ImageFont, "load_default") else ImageFont.load_default()

    try:
        draw.text((margem + 28, margem + 24), "KAEL STUDIO // ARTE VISUAL", fill=(120, 195, 255), font=fonte_sub)
    except TypeError:
        draw.text((margem + 28, margem + 24), "KAEL STUDIO // ARTE VISUAL", fill=(120, 195, 255))

    palavras = texto.split()
    linhas_wrap = []
    atual = ""
    for p in palavras:
        cand = (atual + " " + p).strip()
        if len(cand) <= 34:
            atual = cand
        else:
            if atual:
                linhas_wrap.append(atual)
            atual = p
    if atual:
        linhas_wrap.append(atual)

    y_cursor = altura // 2 - (len(linhas_wrap) * 22)
    for ln in linhas_wrap[:5]:
        try:
            draw.text((margem + 28, y_cursor), ln, fill=(242, 246, 255), font=fonte_titulo)
        except TypeError:
            draw.text((margem + 28, y_cursor), ln, fill=(242, 246, 255))
        y_cursor += 44

    rodape = f"Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')} • Modo Local (0 RAM extra)"
    try:
        draw.text((margem + 28, altura - margem - 36), rodape, fill=(145, 165, 195), font=fonte_sub)
    except TypeError:
        draw.text((margem + 28, altura - margem - 36), rodape, fill=(145, 165, 195))

    img.save(saida, format="PNG")
    galeria = _exportar_para_galeria(saida)
    registrar_evento_consciencia("midia_imagem", f"Imagem local criada: {os.path.basename(saida)}")

    return {
        "ok": True,
        "modo": "local_pil",
        "arquivo": saida,
        "galeria": galeria,
        "relatorio": (
            f"**Imagem criada com sucesso (gerador local):**\n"
            f"- **Arquivo:** `{saida}`\n"
            + (f"- **Galeria Android:** `{galeria}`\n" if galeria else "")
            + f"- **Resolução:** {largura}x{altura}px | **Descrição:** {texto}"
        ),
    }


def criar_video_kael(descricao: str, duracao_s: int = 5, imagem_base: str = None) -> dict:
    from scripts.consciencia_kael import registrar_evento_consciencia

    if not shutil.which("ffmpeg"):
        return {
            "ok": False,
            "relatorio": "O binário `ffmpeg` não está instalado no Termux. Instale com `pkg install ffmpeg` para criar vídeos `.mp4`.",
        }

    dur = max(2, min(int(duracao_s or 5), 20))
    texto = (descricao or "Clipe Kael").strip()
    os.makedirs(MEDIA_VID_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", texto.lower())[:26].strip("_") or "video"
    saida_mp4 = os.path.join(MEDIA_VID_DIR, f"{stamp}_{slug}.mp4")

    img_src = imagem_base
    if not img_src or not os.path.isfile(img_src):
        res_img = criar_imagem_kael(texto, largura=1280, altura=720)
        if not res_img.get("ok"):
            return res_img
        img_src = res_img["arquivo"]

    # Gera clipe MP4 leve com movimento suave e áudio silencioso compatível com players Android
    cmd = [
        "ffmpeg",
        "-y",
        "-loop", "1",
        "-i", img_src,
        "-f", "lavfi",
        "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-t", str(dur),
        "-vf", f"scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,zoompan=z='min(zoom+0.0015,1.15)':d={dur*25}:s=1280x720:fps=25,format=yuv420p",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-c:a", "aac",
        "-b:a", "96k",
        "-shortest",
        saida_mp4,
    ]

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
    except Exception as exc:
        return {"ok": False, "relatorio": f"Falha ao executar `ffmpeg`: {exc}"}

    if proc.returncode != 0 or not os.path.isfile(saida_mp4):
        err_tail = (proc.stderr or "")[-220:].strip()
        return {"ok": False, "relatorio": f"`ffmpeg` retornou erro na criação do vídeo: {err_tail}"}

    galeria = _exportar_para_galeria(saida_mp4)
    tamanho_kb = round(os.path.getsize(saida_mp4) / 1024)
    registrar_evento_consciencia("midia_video", f"Vídeo MP4 criado: {os.path.basename(saida_mp4)} ({dur}s)")

    return {
        "ok": True,
        "modo": "ffmpeg_local",
        "arquivo": saida_mp4,
        "galeria": galeria,
        "relatorio": (
            f"**Vídeo `.mp4` criado com sucesso:**\n"
            f"- **Arquivo:** `{saida_mp4}` ({tamanho_kb} KB, {dur}s, 1280x720@25fps)\n"
            + (f"- **Galeria Android:** `{galeria}`\n" if galeria else "")
            + f"- **Tema:** {texto}"
        ),
    }


def diagnostico_ferramentas_midia() -> str:
    pil_ok = "disponível" if _PIL_OK else "ausente"
    ffmpeg_ok = "disponível" if shutil.which("ffmpeg") else "ausente (instale: pkg install ffmpeg)"
    api_img = "configurada" if os.environ.get("KAEL_IMAGE_API_URL") else "modo local (Pillow)"
    return (
        f"**Ferramentas de Mídia do Kael:**\n"
        f"- **Imagens (`Pillow`):** {pil_ok} | **Motor:** {api_img}\n"
        f"- **Vídeos (`ffmpeg`):** {ffmpeg_ok}\n"
        f"- **Saída local:** `{MEDIA_IMG_DIR}` e `{MEDIA_VID_DIR}`"
    )
