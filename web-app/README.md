# Web app

The Angular 16 frontend of the parking status application. It requires Node 18.

Install the dependencies with `npm ci`.

## Development

Run against a mock backend that alternates between an available and a taken result:

1. `npm run start:backend-mock-server` starts the mock on `http://localhost:1337`.
2. `npm run start:dev-local` serves the app on `http://localhost:4200` and proxies to the mock.

## Build

`npm run build` writes the production build to `target/web-app` in the repository root. The [Dockerfile](../Dockerfile) runs the same build and the server serves its output.
