import importlib
import json
import sys
import unittest
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

import torch


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = PROJECT_ROOT / "models_registry.json"

package_name = "quantity_test_pkg"
if package_name not in sys.modules:
    module = ModuleType(package_name)
    module.__path__ = [str(PROJECT_ROOT)]
    sys.modules[package_name] = module

node_factory = importlib.import_module(f"{package_name}.nodes.node_factory")
base = importlib.import_module(f"{package_name}.core.base")


class QuantityTests(unittest.TestCase):
    def test_requested_image_nodes_expose_quantity(self):
        with REGISTRY_PATH.open("r", encoding="utf-8") as handle:
            registry = json.load(handle)
        by_class = {model["class_name"]: model for model in registry}

        for class_name in (
            "RhartImageNG31FlashTextToImage",
            "RhartImageNG31FlashImageToImage",
            "RhartImageNG31FlashOfficialTextToImage",
            "RhartImageNG31FlashOfficialImageToImage",
            "RhartImageG2ImageToImage",
            "RhartImageG2TextToImage",
            "RhartImageG2OfficialTextToImage",
            "RhartImageG2OfficialImageToImage",
        ):
            with self.subTest(class_name=class_name):
                node_class = node_factory.create_node_class(by_class[class_name])
                optional_inputs = node_class.INPUT_TYPES()["optional"]
                self.assertIn("quantity", optional_inputs)
                self.assertEqual(
                    optional_inputs["quantity"],
                    ("INT", {"default": 1, "min": 1, "max": 20, "step": 1, "display": "number"}),
                )

    def test_quantity_submits_multiple_tasks_and_merges_images(self):
        model_def = {
            "class_name": "QuantitySmokeImageNode",
            "display_name": "Quantity Smoke Image Node",
            "endpoint": "example/image",
            "output_type": "image",
            "category": "RunningHub/Test",
            "supports_quantity": True,
            "params": [
                {
                    "fieldKey": "prompt",
                    "type": "STRING",
                    "required": True,
                    "label": "prompt",
                    "description": "prompt",
                }
            ],
        }
        node_class = node_factory.create_node_class(model_def)
        node = node_class()

        submitted_payloads = []

        def fake_submit(endpoint, payload, api_key, base_url, timeout, logger_prefix):
            self.assertEqual(endpoint, "example/image")
            submitted_payloads.append(dict(payload))
            return f"task-{len(submitted_payloads)}"

        def fake_poll(task_id, api_key, base_url, polling_interval, max_polling_time, on_progress, logger_prefix):
            return [f"https://example.com/{task_id}.png"], {"taskId": task_id}

        def fake_download(urls, logger_prefix):
            value = float(len(submitted_payloads))
            return torch.full((1, 1, 1, 3), value)

        fake_config = {
            "api_key": "test-key",
            "base_url": "https://example.com/openapi/v2",
            "timeout": 5,
            "polling_interval": 0,
            "max_polling_time": 1,
        }

        with patch.object(base, "get_config", return_value=fake_config), patch.object(
            base,
            "submit",
            side_effect=fake_submit,
        ), patch.object(
            base,
            "poll",
            side_effect=fake_poll,
        ), patch.object(
            node_factory,
            "download_images_to_tensor",
            side_effect=fake_download,
        ):
            result = node.execute(prompt="same prompt", seed=100, quantity=3, api_config={})

        image, urls, response = result["result"]
        self.assertEqual(tuple(image.shape), (3, 1, 1, 3))
        self.assertEqual(urls.splitlines(), [
            "https://example.com/task-1.png",
            "https://example.com/task-2.png",
            "https://example.com/task-3.png",
        ])
        self.assertIn("[1/3] seed=100", response)
        self.assertIn("[3/3] seed=102", response)
        self.assertEqual(len(submitted_payloads), 3)
        for payload in submitted_payloads:
            self.assertEqual(payload["prompt"], "same prompt")
            self.assertEqual(payload["appCode"], "comfyui_rh_openapi")
            self.assertNotIn("seed", payload)
            self.assertNotIn("quantity", payload)


if __name__ == "__main__":
    unittest.main()
