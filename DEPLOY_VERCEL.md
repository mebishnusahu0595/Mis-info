Deploying this repo to Vercel

Goal
- Serve HackOMania coding-files Index.html as the site root `/`
- Serve the frontend chat UI at `/chat` and static assets under `/static/*`

What I added
- `vercel.json` with routes mapping `/` -> `HackOMania-0.2/HackOMania/coding-files/Index.html`, `/chat` -> `frontend/index.html`, and `/static/*` -> `frontend/static/*`.

Two simple deploy options

1) Git integration (recommended)
- Push your repository to GitHub/GitLab/Bitbucket.
- In Vercel, import the project and choose the repo.
- Vercel will detect a static project; the `vercel.json` routes will be applied automatically.
- Visit the assigned Vercel URL. `/` will serve your HackOMania index, `/chat` will serve the frontend chat.

2) Vercel CLI (quick test)
- Install Vercel CLI:

  npm i -g vercel

- From repo root, run:

  vercel login
  vercel --prod

- When prompted, accept defaults or choose project name. The `vercel.json` file will route paths as configured.

Notes & tips
- If your frontend static code expects the API at the same origin, update `frontend/static/app.js` to set `window.API_BASE` to your backend URL after deployment, or modify the file to detect the runtime origin.
- If you plan to deploy the backend as well, deploy it separately (Render or Vercel serverless functions). For local backend calls set `window.API_BASE` accordingly.
- Static assets under `frontend/static` will be cached by Vercel's CDN.

If you want, I can:
- Add a small build step to inject the backend URL into the static JS at deploy time.
- Convert the backend to serverless functions for full Vercel hosting (may require refactoring heavy ML deps).

*** End of file