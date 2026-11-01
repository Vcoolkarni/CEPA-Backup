# Plant-disease model architecture recommendation

**Choose a pretrained EfficientNet-B0 image-level, four-output multi-label classifier as CEPA's first plant-disease architecture, conditional on verified data. Do not train it yet.** Each output represents evidence that a supported disease is visible **somewhere in the image**, not a plant instance or a lesion location. Add a reviewed image-quality/unknown pathway and an explicit abstain/not-assessable response. Do not turn four outputs into a forced four-way softmax.

## Why this architecture

The local environment already has PyTorch 2.14.0+cu130, TorchVision 0.29.0+cu130 and a CUDA-visible NVIDIA RTX 4050 Laptop GPU with 6 GB VRAM. [TorchVision's EfficientNet-B0 weights](https://docs.pytorch.org/vision/main/models/generated/torchvision.models.efficientnet_b0.html) are about 5.3 million parameters, 0.39 GFLOPs and 20.5 MB. This is a practical first transfer-learning candidate, not a measured CEPA performance claim. The [PyTorch transfer-learning guide](https://docs.pytorch.org/tutorials/beginner/transfer_learning_tutorial) supports a staged frozen-feature-extractor then fine-tuning approach. Start with a memory benchmark when training is separately authorized; 6 GB VRAM does not guarantee a particular batch size.

Use four sigmoid logits with masked targets for `unknown` disease states; [PyTorch's BCEWithLogitsLoss](https://docs.pytorch.org/docs/2.14/generated/torch.nn.BCEWithLogitsLoss.html) is appropriate for validated multi-label targets. Compute positive-class weights from **training originals only**, not from test/augmented images; tune decision thresholds on validation and assess calibration/abstention. Do not use class weighting as a substitute for missing Botrytis/Downy examples. Preserve whole-image content via aspect-ratio-preserving resize/letterbox or validated full-frame transform: the default ImageNet 224 center crop can cut off edge symptoms. Validate transforms on field and COLD samples before training.

| Alternative | Role | Reason |
| --- | --- | --- |
| [ResNet-18](https://docs.pytorch.org/vision/main/models/generated/torchvision.models.resnet18.html) | Reproducible comparison baseline | About 11.7 million parameters and 1.81 GFLOPs; readily available pretrained weights and straightforward fine-tuning. |
| [MobileNetV3-Large](https://docs.pytorch.org/vision/main/models) | Efficiency comparison if local inference speed matters | About 5.5 million parameters and 0.22 GFLOPs; do not assume better disease accuracy without CEPA validation. |
| Larger ViT / large CNN | Defer | More data and compute demand without evidence of benefit for current sparse/imbalanced classes. |
| Symptom-region YOLO detector | Future localization module only | Existing boxes and diagnoses are unverified; COLD has no boxes. Training now would give misleading plant/location claims. |

## Hybrid path

Stage 1: a validated image-level classifier reports one or more disease candidates for a scene and can abstain. Stage 2, **only after independent box/mask annotation QA**, a separate detector/segmenter marks symptom regions. A further plant-instance annotation layer is needed before assigning symptoms to individual plants or counting diseased plants. The classifier may prioritize review, but it must not fabricate geometry or certify a detector's boxes. Both modules remain separate from CEPA's harvested-bulb model. Inference can remain on the RTX 4050 worker and exchange versioned results with the backend later; no worker/API change is made here.
