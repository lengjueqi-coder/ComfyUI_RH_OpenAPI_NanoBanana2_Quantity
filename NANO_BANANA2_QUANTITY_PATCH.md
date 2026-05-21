# Image Quantity Patch

This fork adds a `quantity` control to selected RunningHub image nodes.

Affected Nano Banana2 / Gemini 3.1 Flash nodes:

- `RH_RhartImageNG31FlashTextToImage`
- `RH_RhartImageNG31FlashImageToImage`
- `RH_RhartImageNG31FlashOfficialTextToImage`
- `RH_RhartImageNG31FlashOfficialImageToImage`

Affected GPT Image 2 nodes:

- `RH_RhartImageG2TextToImage`
- `RH_RhartImageG2ImageToImage`
- `RH_RhartImageG2OfficialTextToImage`
- `RH_RhartImageG2OfficialImageToImage`

## Behavior

- `quantity=1`: current behavior.
- `quantity=N`: submits the same RunningHub OpenAPI request N times in one ComfyUI node execution.
- `prompt`, reference images, `aspectRatio`, `resolution`, channel/endpoint, and all other model parameters stay unchanged.
- If `seed` is present, response labels show `seed`, `seed+1`, `seed+2`, etc.
- The RunningHub OpenAPI model registry for these endpoints does not expose a seed parameter, so `seed` is not sent to the API payload.
- Image outputs from all successful runs are concatenated into one ComfyUI IMAGE batch.
- URL and response outputs contain one block per run.

## Why repeat submissions instead of sending a batch field?

The RunningHub OpenAPI registry currently exposes these Nano Banana2 parameters:

- `imageUrls`
- `prompt`
- `aspectRatio`
- `resolution`

The GPT Image 2 nodes similarly expose model parameters such as:

- `imageUrls`
- `prompt`
- `aspectRatio`
- `resolution`
- `quality`

There is no documented `quantity`, `image_count`, `num_outputs`, or batch-count field for these endpoints.

Therefore this patch implements the requested workflow by submitting multiple tasks with unchanged inputs and merging the resulting images.

## Validation

Tested locally with a Python 3.12 virtual environment:

```bash
python -m py_compile core/base.py nodes/node_factory.py tests/test_quantity.py
python -m unittest tests.test_quantity -v
python -m unittest tests.test_quantity tests.test_task tests.test_llm_chat tests.test_asset_nodes -v
```

Results:

- `tests.test_quantity`: 2 passed
- selected regression tests: 16 passed

Also verified package-level loading:

- plugin registers 341 nodes
- all 4 Nano Banana2 / Gemini 3.1 Flash nodes expose `quantity`
- all 4 GPT Image 2 nodes expose `quantity`
- `quantity` spec is `INT`, default `1`, min `1`, max `20`
