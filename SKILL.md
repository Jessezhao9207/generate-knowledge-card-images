---
name: generate-knowledge-card-images
description: Generate finished 3:4 vertical knowledge-card infographic images from notes, articles, outlines, transcripts, screenshots, or mixed source material. Use when Codex should analyze content, split it into standalone Xiaohongshu-style knowledge cards, create one complete image prompt per page, ask for page-plan confirmation, then call the image generation tool to render each card image instead of only outputting prompts. Also use when the user asks to turn material directly into knowledge-card images, 小红书知识卡片成图, 3:4 竖版信息图生图, or prompts plus generated images.
---

# Generate Knowledge Card Images

## Overview
Turn user material into one or more finished standalone 3:4 vertical knowledge-card infographic images.

This skill extends `generate-knowledge-card-prompts`: first create rigorous per-page drawing prompts, then generate images from those prompts after the user confirms the page plan and generation mode.

## Workflow
1. On the first reply, if the user has not provided source content yet, output the fixed onboarding text from `references/output-template.md`.
2. After receiving user content, extract the first line as the main title for page 1 unless the user explicitly provides another title.
3. For non-trivial inputs, run `scripts/analyze_content.py` on the source text to get a first-pass analysis for title extraction, character counts, point counts, structure depth, estimated page count, and suggested pagination.
4. Estimate content volume by combining script output with manual judgment about logic, emphasis, and readability.
5. Decide whether to split the content by using `references/splitting-rules.md`.
6. Use the script pagination plan as a draft, then refine page boundaries so each page has a clear theme and can stand alone as an independent image.
7. Tell the user the recommended page count and propose a page-by-page content plan before generating prompts or images.
8. Wait for the user to confirm the page plan when the input is long, ambiguous, or likely to produce multiple images.
9. Ask whether to generate images immediately after prompts. If the user already asked for final images, treat this as confirmed and proceed after the page plan is confirmed.
10. Choose one consistent visual style for the whole set by using `references/styles.md`.
11. Choose the most suitable layout for each page by using `references/layouts.md`, prioritizing layouts with vertical suitability of `★★★★☆` or `★★★★★`.
12. Compress each visible text block to a concise, readable size. Prefer 20-80 Chinese characters per content block unless the user explicitly asks for denser cards.
13. Generate one complete prompt per page by following `references/output-template.md`.
14. Before calling image generation, convert each prompt into a direct image-generation prompt that preserves all visible text in backticks and keeps layout instructions non-renderable.
15. Call the built-in `image_gen` tool once per card image. Distinct cards require distinct calls; do not ask for multiple separate card pages in one generation call.
16. Show each generated image inline when available. If images are meant for a project or the user names a destination, save or move the final files there after generation.
17. After generation, summarize which cards were generated, include the prompt set or offer to output it if the user wants to reuse it, and ask for targeted revision notes only when iteration is needed.

## Image Generation Rules
- Use the built-in `image_gen` tool by default for rendering images.
- Generate each page as an independent image with one full 3:4 vertical canvas.
- Never combine multiple pages into a collage, split screen, grid, carousel preview, or multi-panel sheet.
- For a multi-page set, make one tool call per page so each card can be reviewed independently.
- Preserve exact visible text from the prompt. Every intended visible text fragment must remain wrapped in backticks.
- Treat non-backticked words as instructions only and never as renderable text.
- Include negative guidance in every generation prompt: no collage, no split screen, no extra text, no watermark, no distorted Chinese text, no duplicated labels.
- If text accuracy is critical, warn the user that image models may still make text mistakes and offer a prompt-only fallback for external models.
- If a generated card has broken or incorrect visible text, revise the prompt by reducing text density, enlarging text areas, and making the target text shorter before regenerating.

## Hard Rules
- Wrap every visible text fragment in backticks.
- Treat layout ratios and position hints such as `顶部15-20%` or `左侧1/3` as non-renderable layout guidance.
- Describe positions by container or named region, not by vague directions alone.
- Bind each illustration to the text item it supports instead of listing illustrations separately.
- Keep illustration descriptions consistent with the selected visual style and never mix styles across one card set.
- Make the first page title visually dominant.
- Use the user's first line as the main title unless the user explicitly overrides it.
- If producing multiple images, clearly number them and keep the same series style, palette, typography, and illustration language.

## Conversation Rules
- Before generating final images, explain the recommended page split and ask the user to confirm the page-by-page text plan unless the source is very short and the user explicitly asked for immediate generation.
- If the user wants fewer steps, combine prompt output and image generation after the page plan is confirmed.
- If the user shares reference images, ask whether to borrow visual style, content structure, illustration style, or color direction before prompt finalization.
- If the user asks for prompt compression for model limits, shorten wording while preserving page independence, backtick rules, and style consistency.
- If the user wants editable prompts only, use `generate-knowledge-card-prompts` instead.

## Script Usage
- Use `scripts/analyze_content.py <path-to-file>` when the user provides a local file.
- Use `cat content.txt | python3 scripts/analyze_content.py --stdin` when the content is easier to pipe in directly.
- Use `--format json` when structured output is more helpful than markdown.
- Treat the script as a fast baseline, not a final answer. Adjust page count or boundaries when the logic flow of the material suggests a better split.

## Reference Map
- Read `references/splitting-rules.md` for page-count heuristics, title handling, and page planning rules.
- Read `references/layouts.md` for the 30 layout options and selection guidance.
- Read `references/styles.md` for the 30 visual styles and illustration specs.
- Read `references/output-template.md` for the fixed onboarding note, confirmation phrasing, per-page prompt template, and fixed closing note.
- Use `scripts/analyze_content.py` when the material is long enough that counts and first-pass grouping will save time or reduce mistakes.
