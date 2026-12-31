import asyncio
import json
import logging
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from aiohttp import web
from ai_edge_litert.interpreter import Interpreter
from PIL import Image

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
logger = logging.getLogger(__name__)

CAMERA_ADDRESS = os.environ.get('CAMERA_ADDRESS')
MOCK_IMAGE = os.environ.get('MOCK_IMAGE')  # stand-in frame while the camera stream is unavailable
if not (CAMERA_ADDRESS or MOCK_IMAGE):
    raise SystemExit('Set CAMERA_ADDRESS (or MOCK_IMAGE)')
if MOCK_IMAGE:
    if not Path(MOCK_IMAGE).is_file():
        raise SystemExit(f'MOCK_IMAGE not found: {MOCK_IMAGE}')
    logger.warning(f'Mock mode: serving {MOCK_IMAGE} instead of the camera')
HOST = os.environ.get('HOST', '127.0.0.1')
PORT = 8080

BASE_DIR = Path(__file__).parent
MODEL_PATH = BASE_DIR / 'model' / 'model.tflite'
STATIC_DIR = BASE_DIR / 'static'
IMAGES_DIR = BASE_DIR / 'images'

REFRESH_DELAY_SECONDS = 15
CAPTURE_TIMEOUT_SECONDS = 30
IMAGES_TO_KEEP = 5  # clients may still be loading the previous image

img_height = 180
img_width = 180
class_names = ['available', 'taken']

logger.info('Loading TFLite model...')
classify_lite = Interpreter(model_path=str(MODEL_PATH)).get_signature_runner('serving_default')

clients: set[web.WebSocketResponse] = set()
refresh_task: asyncio.Task | None = None


def softmax(z):
    e_x = np.exp(z - np.max(z, axis=1, keepdims=True))
    return e_x / np.sum(e_x, axis=1, keepdims=True)


def classify(image_path):
    image = Image.open(image_path).resize((img_width, img_height)).convert(mode='RGB')
    image_array = np.array(image, dtype=np.float32)[None, :, :, :]

    predictions_lite = classify_lite(rescaling_1_input=image_array)['dense_1']
    score_lite = softmax(predictions_lite)
    prediction_label = class_names[np.argmax(score_lite)]
    confidence = float(np.max(score_lite))
    logger.info(f'{image_path.name}: {prediction_label} ({100 * confidence:.2f}% confidence)')

    return prediction_label == 'available', confidence


def redact_url(text):
    # match up to the last @, since the password itself may contain one
    return re.sub(r'//\S*@', '//<credentials>@', text.replace(CAMERA_ADDRESS, '<camera address>'))


async def capture():
    target_file = IMAGES_DIR / datetime.now().strftime('image--%d-%m-%Y--%H-%M-%S.jpeg')
    if MOCK_IMAGE:
        shutil.copyfile(MOCK_IMAGE, target_file)
        return target_file

    process = await asyncio.create_subprocess_exec(
        'ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error',
        '-err_detect', 'aggressive', '-fflags', 'discardcorrupt', '-y',
        '-rtsp_transport', 'tcp', '-timeout', '10000000',
        '-i', CAMERA_ADDRESS, '-vframes', '1', str(target_file),
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        _, stderr = await asyncio.wait_for(process.communicate(), CAPTURE_TIMEOUT_SECONDS)
        if process.returncode != 0:
            # ffmpeg echoes the input URL, which carries the camera credentials
            error = redact_url(stderr.decode(errors='replace')).strip()
            raise RuntimeError(f'ffmpeg exited with code {process.returncode}: {error}')
    except BaseException:  # also on timeout/cancel: don't leave ffmpeg or a partial image behind
        if process.returncode is None:
            process.kill()
            await process.wait()
        target_file.unlink(missing_ok=True)
        raise
    return target_file


def remove_old_images():
    for old_image in sorted(IMAGES_DIR.glob('*.jpeg'), key=os.path.getmtime)[:-IMAGES_TO_KEEP]:
        old_image.unlink()


async def check():
    """Capture a fresh frame and classify it: (image file, is available, confidence)."""
    image_file = await capture()
    is_available, confidence = await asyncio.to_thread(classify, image_file)
    remove_old_images()
    return image_file, is_available, confidence


async def broadcast(message):
    data = json.dumps(message)
    await asyncio.gather(*(ws.send_str(data) for ws in clients), return_exceptions=True)


async def refresh_loop():
    # capture → analyze → notify, then wait before the next round, for as long as anyone is connected
    while clients:
        await broadcast({'type': 'loading'})
        try:
            image_file, is_available, _ = await check()
            await broadcast({
                'type': 'update',
                'slots': [{'available': is_available}] * 5,
                'image': f'images/{image_file.name}',
                'lastUpdate': datetime.now(timezone.utc).isoformat(),
            })
        except Exception:
            logger.exception('refresh failed')
            await broadcast({'type': 'error'})
        await asyncio.sleep(REFRESH_DELAY_SECONDS)
    logger.info('no connections present - refresh loop stopped')


async def ws_handler(request):
    global refresh_task
    ws = web.WebSocketResponse(heartbeat=30)  # drop clients that vanish without closing (e.g. a sleeping phone)
    await ws.prepare(request)

    clients.add(ws)
    logger.info(f'client connected ({len(clients)} active connections)')
    if refresh_task is None or refresh_task.done():
        refresh_task = asyncio.create_task(refresh_loop())

    try:
        async for _ in ws:
            pass  # clients only listen
    finally:
        clients.discard(ws)
        logger.info(f'client disconnected ({len(clients)} active connections)')
    return ws


async def index_handler(_request):
    return web.FileResponse(STATIC_DIR / 'index.html')


def create_app():
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    app = web.Application()
    app.router.add_get('/ws', ws_handler)
    app.router.add_static('/images/', IMAGES_DIR)
    app.router.add_get('/', index_handler)
    app.router.add_static('/', STATIC_DIR)
    return app


if __name__ == '__main__':
    web.run_app(create_app(), host=HOST, port=PORT)
