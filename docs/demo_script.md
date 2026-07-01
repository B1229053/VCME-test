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
8. Explain that the local demo backend creates an MP4 to validate the workflow.
9. Explain that the same VCU-lite request can be routed to Replicate, VACE, or Wan for real generation.

## Real AI Generation Demo Flow

1. Open VCME-test and prepare the request.
2. Show the generated VCU-lite JSON.
3. Copy the prompt and use one of the recommended free Hugging Face Wan/VACE Spaces.
4. Generate a short MP4 in the external Space.
5. Upload the generated MP4 back into VCME.
6. Show before/after media and the saved job record.

## App Steps For The Main Path

1. Select `Backend = external_ai`.
2. Select the editing mode.
3. Upload input media when using image-to-video or video-to-video.
4. Enter the prompt.
5. Click `Prepare external AI request`.
6. Open the recommended Hugging Face Space.
7. Generate and download the MP4.
8. Return to VCME-test and upload the generated MP4.
9. Click `Import generated output`.

## Presentation Summary

This project builds a short-video editing tool inspired by VACE. Instead of hard-coding each editing task separately, the system converts user operations into a unified VCU-lite format. This makes the frontend independent from the generation model and allows future backends such as VACE, Wan, or hosted video generation APIs.

For the first real generation demo, the generation step will use free Hugging Face Wan/VACE Spaces. VCME-test will handle request preparation, VCU-lite logging, before/after display, and output record management.

## Honest Demo Wording

Use this wording if showing the local backend:

```text
This is the local demo backend. It creates a real MP4 so we can demonstrate the full editing workflow and VCU-lite data structure. The generation backend is replaceable; the next step is to connect the same request format to VACE or a hosted video model.
```

Use this wording when showing the external AI workflow:

```text
The real AI generation step is currently routed to a free Wan/VACE Hugging Face Space. VCME prepares the structured VCU-lite request and imports the generated MP4 back for comparison and record keeping.
```
