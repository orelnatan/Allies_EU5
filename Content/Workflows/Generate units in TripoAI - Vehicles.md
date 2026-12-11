
## Generate multiview images

- Use GPT/Gemini/Clode etc to create prompts
- Generate multiview images in TripoAI

## Generate 3D model in TripoAI

- Click "Multiview to 3D", and under "Model" tab, click "HD Model".
- Under "Geometry & Texture": Texture - 4K, Triangle - 12,000.
- Leave all the rest as it is, Hit "Generate".

## Use Segmentation tool


## Export to Dasktop

- The exported 3D is a model with state - "Brand New"

## Scale (agreed 2026-12-11)

- **Zero Hour game sizes, approved by eye (not real size):** soldier ≈ 1.45 m, D7 dozer ≈ 3.4 m, medium tank (Sherman) ≈ 3.0 m, heavy tank (Tiger, Pershing…) ≈ 4.0 m. Size a new vehicle by its class (1 Unreal unit = 1 cm).
- Size the model in Blender at its game size, in cm, before export, so it comes into Unreal at scale 1. Then confirm it by eye in PIE next to the dozer.
- The full table and status are in the `vehicle-pipeline` skill. The building side is in `Building Pipeline – Blender → Unreal.md` §2.1 "Scale standard".
