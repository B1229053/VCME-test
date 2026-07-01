# Demo Script

## One-Minute Demo

1. Open the VCME-test app.
2. Upload a short input video or image.
3. Choose an editing mode.
4. Enter a prompt, for example:

```text
Turn this clip into a cinematic rainy cyberpunk street scene.
```

5. Press Generate.
6. Show the VCU-lite JSON:

```text
T = prompt
F = source footage
M = null in the first demo
```

7. Show before and after media.
8. Explain that future work adds mask-based local editing and a VACE/Wan backend.

## Presentation Summary

This project builds a short-video editing tool inspired by VACE. Instead of hard-coding each editing task separately, the system converts user operations into a unified VCU-lite format. This makes the frontend independent from the generation model and allows future backends such as VACE, Wan, or hosted video generation APIs.

