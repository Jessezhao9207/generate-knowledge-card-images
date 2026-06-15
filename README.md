# generate-knowledge-card-images

Generate finished 3:4 vertical knowledge-card infographic images from notes, articles, outlines, transcripts, screenshots, or mixed source material.

This Codex skill analyzes source content, splits it into standalone Xiaohongshu-style knowledge cards, creates one complete image prompt per page, asks for page-plan confirmation, then renders the final card images with the built-in image generation tool.

## What It Does

- Turns long-form content into a page-by-page knowledge-card plan.
- Creates one complete drawing prompt for each 3:4 vertical card.
- Keeps visible text wrapped in backticks so image models know what text must be rendered.
- Uses consistent series style, palette, typography, and illustration language.
- Calls image generation once per card, so each image can be reviewed independently.

## Install

If you use Codex skills, add this folder to your skills directory or install it from GitHub once published:

```bash
npx skills add Jessezhao9207/generate-knowledge-card-images
```

## Usage

Ask Codex:

```text
Use $generate-knowledge-card-images to turn this article into 5 Xiaohongshu knowledge-card images.
```

Then paste your source material. The skill will propose a page plan first, wait for confirmation, and then generate the finished images.

## Files

- `SKILL.md` - main workflow and rules.
- `references/` - splitting rules, visual styles, layout library, and output templates.
- `scripts/analyze_content.py` - helper script for content analysis and pagination suggestions.
- `agents/openai.yaml` - agent metadata.

## Notes

Image models may still make mistakes when rendering dense Chinese text. For critical text accuracy, reduce text density per card or use the generated prompts in an external design workflow.
