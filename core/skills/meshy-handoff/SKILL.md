---
name: meshy-handoff
description: How {{GAME_TITLE}} uses Meshy. The user generates on the Meshy web; the Lead specifies the upload images and web settings; the result goes to blender-modeler together with the approved reference image. Load when a new 3D part or prop is needed.
---

# Meshy handoff (never via API)

- Never call the Meshy API or any Meshy MCP. The user generates on the Meshy website.
  (Web results can be regenerated for free a few times per result; API results cannot, and an
  API key would have to live somewhere on disk.)
- First there must be an approved reference image (reference sheet: front, left, back, right
  views with FRONT / LEFT / BACK / RIGHT labels under each view, plus detail zoom panels).
- The Lead tells the user, one by one, which images to upload
  (`{{SOURCE_ART_DIR}}/Props/<asset>/MeshyInput/Upload/<part>/`) and which web settings to use.
  Choose the upload form by case and confirm it with the user:
  - four multi-view images without text (front first, then back, left, right; plain single-colour
    background, only the object, same size and position in all four): the default for props;
  - one sheet (views per direction with FRONT / LEFT / BACK / RIGHT labels): for things with a lot
    of inner detail, such as an elevator. An unlabeled multi-panel sheet makes Meshy build
    several separate objects.
- Web settings notes (checked once on the Meshy web; they change between Meshy versions, so
  recheck them against the site when something looks different):
  - multi-view takes at most 4 images;
  - multi-view and Smart Topology cannot be used together;
  - Image Enhancement redraws the input and can change details: turn it off when the picture
    is good enough;
  - Meshy's height estimate can be wrong: the modeler scales to the design size in Blender.
- The user puts the result in `{{SOURCE_ART_DIR}}/Props/<asset>/Meshy/<part>/` and the Lead hands
  it to `blender-modeler` together with the approved reference image. Without both, the
  modeler reports blocked. The image wins on look and detail, Meshy on 3D proportions and the
  faces the image does not show; small elements come from the detail inventory numbers, never
  from Meshy.
- Questions to the user are numbered lines in chat.
