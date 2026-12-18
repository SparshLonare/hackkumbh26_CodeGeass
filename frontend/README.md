# BIOTRACE

Biological Tracking & Research Analysis Computational Environment.

The frontend is a React, TypeScript, and Vite application.

## Run locally

From the `frontend` folder:

```powershell
npm install
npm run dev
```

For a production build:

```powershell
npm run build
npm run preview
```

## Feature status

- The anatomy page contains an interactive 3D view with Bones, Skin, and Tissues layers, camera controls, structure selection, and disease evidence categories. Confirm the current model attribution and license notices in the viewer before redistributing.
- Login, registration, and password recovery are interface-only. The Python backend does not currently provide authentication endpoints, so these screens do not create accounts, sign users in, send reset messages, or store passwords. Use the public demo link to explore the existing pages.
- Disease evidence and research modules remain demonstration data unless explicitly connected to a backend API.
- Disease search covers the built-in starter profiles only; it is not an external medical database search.
