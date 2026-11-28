# Live connector v4.4 — 29 November 2026

1. Stop the old Colab worker runtime so it cannot keep running old jobs.
2. Open https://colab.research.google.com/drive/1TsVQRs9yfkkuUhA52ZI69paRXGOVP-1k
3. Select a T4 GPU and run all cells. Authorize the existing Drive mount if prompted.
4. Wait for the tunnel URL, session token and CONNECTOR READY. No smoke generations run automatically.
5. Open https://fashionfit-cjtw7pn33-mutee-ur-rehmans-projects.vercel.app/studio
6. Connect using the newly printed URL and token. Upload the two real test images and select FASHN with Model-Worn for a donor catalog photograph. Leave Gemini options disabled.
7. Click Generate once. Keep Colab and the website open. The first request may download weights; FASHN previously took about 7 minutes for inference on the T4.
8. The connector waits automatically when busy, then polls the accepted job. Identical retries on the same worker recover its existing job for up to one hour, subject to the four-completed-result retention limit. A restarted runtime loses in-memory receipts.
9. Download PNG and inspect the image. Software tests do not establish visual quality or a completed live website GPU run.

Verified locally: 29 Python tests; 12 Node tests; 3 rendered React tests; production frontend build; notebook Python syntax. Preview opened in the existing Chrome session. No local neural inference performed. The v4.4 notebook still needs your Colab GPU run.
