# এখন কী? (Ekhon Ki) — web MVP

A personal work assistant: it picks the next task from your time, energy and device, keeps every AI agent you use in one place, and gives marks for doing work properly. Part of an application-based research project.

Live: https://sristy0807.github.io/sristy/apps/ekhon-ki/

The same `index.html` also runs as a Claude artifact. On `*.github.io` (or with `?web=1`) it uses Firebase: Google sign-in, and each user's data in Firestore under `users/{uid}/`.

## Firebase setup (one time, about 10 minutes, free Spark plan)

1. Go to https://console.firebase.google.com → **Add project** (Google Analytics can stay off).
2. **Build → Authentication → Get started → Sign-in method → Google → Enable**, choose a support email, and save.
3. **Authentication → Settings → Authorized domains → Add domain** and enter `sristy0807.github.io`.
4. **Build → Firestore Database → Create database** in production mode. Pick a nearby region, such as `asia-south1`.
5. **Firestore → Rules**: paste the contents of `firestore.rules`, then click **Publish**.
6. **Project settings (gear) → General → Your apps → Web (`</>`)**: register the app, copy the `firebaseConfig` values into `firebase-config.js`, then commit.

Until step 6 is done, the page shows "login not set up yet".

## Data and privacy

- Every user's documents live under `users/{uid}/` (projects, tasks, agents, jobs, marks, log, meta), and the rules let only that user read and write them.
- The Firebase project owner can still see all data in the console. The sign-in screen and Settings say so.
- Research use needs consent: Settings → "গবেষণায় অংশ নিতে রাজি" stores `meta/settings.research = true`. Analyse only users who opted in, and get your supervisor's or ethics office's approval before you use other people's data.

## Local test

```
python3 -m http.server 8000
# open http://localhost:8000/apps/ekhon-ki/?web=1  (add localhost to Authorized domains to sign in locally)
```
