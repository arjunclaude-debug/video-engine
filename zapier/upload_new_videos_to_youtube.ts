// Zapier workflow "Upload New Videos To YouTube" — copy of the live version, for reference.
// Workflow ID 01a25aee-c20e-70b5-b9d5-4e319d457c0d, version 01a25af0-267b-761d-8561-9ed65f7a2431
// Editor: https://zapier.com/workflow/01a25aee-c20e-70b5-b9d5-4e319d457c0d
// Trigger: GoogleDriveCLIAPI@1.25.2 file_in_folder_v2, params { folder: "1iAyvfLOHKtAK3R_2elP2z7CIOuGmmpPB" }
// Connections: drive = bhartiyagehrarajya@gmail.com #2 (0238993f-538f-8aba-9a8c-dd4d190079ae),
//              youtube = YouTube (02cd7ffe-7371-84e6-a4c7-10c1ce2bb697)
// Change it through the Zapier MCP (draft -> test run -> publish), not by editing this file.
import { defineDurable } from "@zapier/zapier-durable";
import { createZapierSdk } from "@zapier/zapier-sdk";
import { z } from "zod";

const sdk = createZapierSdk();

const DRIVE = "GoogleDriveCLIAPI";
const DRIVE_CONNECTION = "drive";
const YOUTUBE = "YouTubeV4CLIAPI";
const YOUTUBE_CONNECTION = "youtube";
const EMAIL = "ZapierMailCLIAPI";
const UPLOAD_FOLDER = "1iAyvfLOHKtAK3R_2elP2z7CIOuGmmpPB"; // My Drive / YouTube uploads
const NOTIFY_TO = "bhartiyagehrarajya@gmail.com";
const CATEGORY_EDUCATION = "27";
const FIND_ATTEMPTS = 5;
const FIND_WAIT_SECONDS = 120;

// A new file in the Drive folder (Google Drive "New File in Folder" record).
const InputSchema = z
  .object({
    id: z.string().nullable().optional(),
    title: z.string().nullable().optional(),
    fileExtension: z.string().nullable().optional(),
    mimeType: z.string().nullable().optional(),
    file: z.string().nullable().optional(),
    alternateLink: z.string().nullable().optional(),
  })
  .loose();

// The details file written next to each video by video-engine's mix step.
const DetailsSchema = z
  .object({
    title: z.string(),
    description: z.string(),
    tags: z.array(z.string()).nullable().optional(),
    language: z.string().nullable().optional(),
  })
  .loose();

export default defineDurable({
  name: "upload-new-videos-to-youtube",
  inputSchema: InputSchema,
  run: async (ctx, rawInput) => {
    const input = InputSchema.parse(rawInput ?? {});
    const title = input.title ?? "";
    const ext = (input.fileExtension ?? title.split(".").pop() ?? "").toLowerCase();

    // Only videos start an upload; the .json details files are read, not uploaded.
    if (ext !== "mp4" || !input.file) {
      return { skipped: true, reason: "not-a-video", title };
    }
    const baseName = title.replace(/\.mp4$/i, "");
    const detailsName = `${baseName}.json`;

    // Find the matching details file; Drive sync may deliver it a little after the video.
    let detailsId: string | null = null;
    for (let attempt = 1; attempt <= FIND_ATTEMPTS && !detailsId; attempt++) {
      if (attempt > 1) await ctx.wait(`wait-for-details-file-${attempt}`, FIND_WAIT_SECONDS);
      const found = await ctx.step(`find-details-file-${attempt}`, async () =>
        sdk.runAction({
          appKey: DRIVE,
          actionType: "search",
          actionKey: "file_v2",
          connection: DRIVE_CONNECTION,
          inputs: { title: detailsName, folder: UPLOAD_FOLDER, search_type: "exact" },
        }),
      );
      const item = found.data[0] as { id?: string } | undefined;
      detailsId = item?.id ?? null;
    }
    if (!detailsId) {
      throw new Error(`No details file "${detailsName}" in YouTube uploads after ${FIND_ATTEMPTS} tries`);
    }

    const detailsText = await ctx.step("read-details-file", async () => {
      const res = await sdk.fetch(`https://www.googleapis.com/drive/v3/files/${detailsId}?alt=media`, {
        connection: DRIVE_CONNECTION,
        method: "GET",
      });
      if (!res.ok) throw new Error(`Drive returned ${res.status} reading ${detailsName}`);
      return res.text();
    });
    const details = DetailsSchema.parse(JSON.parse(detailsText));
    const lang = details.language ?? "en";

    const uploaded = await ctx.step("upload-to-youtube", async () =>
      sdk.runAction({
        appKey: YOUTUBE,
        actionType: "write",
        actionKey: "upload_video",
        connection: YOUTUBE_CONNECTION,
        inputs: {
          title: details.title.slice(0, 100),
          description: details.description.slice(0, 5000),
          video: input.file,
          tags: details.tags ?? [],
          privacy_status: "private",
          made_for_kids: "false",
          notify_subscribers: "false",
          category_id: CATEGORY_EDUCATION,
          default_language: lang,
          default_audio_language: lang,
        },
      }),
    );
    const video = uploaded.data[0] as { id?: string; play_url?: string } | undefined;
    const videoId = video?.id ?? null;
    const link = video?.play_url ?? (videoId ? `https://www.youtube.com/watch?v=${videoId}` : null);

    // A failed notification must not undo or repeat the upload.
    const emailed = await ctx.step("email-upload-link", async () => {
      try {
        await sdk.runAction({
          appKey: EMAIL,
          actionType: "write",
          actionKey: "outbound",
          inputs: {
            to: NOTIFY_TO,
            subject: `Ready to review: ${details.title}`,
            body: `Uploaded as PRIVATE to Bhartiya GehraRajya.\n\n${details.title}\n${link ?? "(no link returned)"}\n\nReview it in YouTube Studio and switch it to Public when you're happy.\n\nSource file: ${title}`,
            from_name: "Video pipeline",
          },
        });
        return { sent: true };
      } catch (e) {
        return { sent: false, error: String(e) };
      }
    });

    return { uploaded: true, videoId, link, title: details.title, language: lang, emailed };
  },
});
