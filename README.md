# Parking Status Application
This is a personal project that solves a specific problem that my family had.

## Motivation

### The problem
My family lives in an apartment building and we do not own a reserved parking spot. The building has 3 shared parking spots that any resident may use, and there are additional spots on the main street that are open to everyone (some closer, some farther).

Every time we drive home we have to work out where to park. The preferred option is inside the building, otherwise the closest spot on the street.

We wanted a tool that tells us in advance whether a parking spot is available, so we can decide where to park before we arrive.

### About this project
The application is:
* Hosted at home with **Docker Compose**.
* Reachable only through a private **Tailscale** network.
* Powered by a machine learning model that is trained with **TensorFlow** and runs with **LiteRT** (formerly TensorFlow Lite).

## Application

### Architecture

![Architecture](docs/architecture.svg)

### Components

The **machine learning** model classifies a camera image as `available` or `taken`. See more information [here](machine-learning/README.md).

The **frontend** is an Angular single-page application ([web-app](web-app/README.md)).

The **backend** is a Python server ([server/main.py](server/main.py)) that serves the web app and pushes updates over WebSocket. While there are connected clients it does the following in a loop:
  1. Capture a screenshot from the camera using ffmpeg.
  2. Analyze the screenshot using the ML model.
  3. Send the result to the connected clients.
  4. Sleep 15 seconds before the next update.

### Communication

The **frontend** and the **backend** communicate over WebSocket:
1. The client opens a WebSocket connection and waits for updates.
2. The backend pushes 3 types of messages to the clients: a **loading** event when a check starts, then an **update** event with the result or an **error** event if the check failed.

## Running

Requires Docker, a Tailscale account with HTTPS certificates enabled, and the 1Password CLI, which supplies the secrets referenced in [secrets.op.env](secrets.op.env).

1. Point the references in `secrets.op.env` at your own 1Password items: a Tailscale auth key and the camera's RTSP URL.
2. Place the trained model at `model/model.tflite` (it is not stored in git).
3. Start with `make up`, stop with `make down`, and follow the logs with `make logs`.
