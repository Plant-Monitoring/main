from pathlib import Path

from growth_color_models import GrowthPredictor, ColorPredictor

try:
    import torch
    TORCH_OK = True
except ImportError:
    TORCH_OK = False
    print("[Torch] PyTorch not installed — growth/colour prediction unavailable.")

_API_DIR = Path(__file__).resolve().parent

growth_model = GrowthPredictor()
color_model = ColorPredictor()

color_checkpoint = torch.load(_API_DIR / "weights/health_model.pth", weights_only=True)
growth_checkpoint = torch.load(_API_DIR / "weights/regression_model.pth", weights_only=True)
color_model.load_state_dict(color_checkpoint["model_state"])
growth_model.out.load_state_dict(growth_checkpoint)

X_mean = color_checkpoint["X_mean"]
X_std = color_checkpoint["X_std"]


def predict(vector):
    flat_vector = list(vector.model_dump().values())
    flat_vector.pop()
    color_before = torch.tensor(vector.color_before).unsqueeze(0)

    inp_norm = (torch.tensor(flat_vector, dtype=torch.float32).unsqueeze(0) - X_mean) / X_std
    inp_c_norm = (torch.tensor(flat_vector).unsqueeze(0) - X_mean) / X_std
    inp_norm = torch.cat([inp_norm, color_before], dim=1)
    inp_c_final = torch.cat([inp_c_norm, color_before], dim=1)

    growth_model.eval()
    color_model.eval()
    with torch.no_grad():
        pred = growth_model(inp_norm).item()
        probs = torch.softmax(color_model(inp_c_final), dim=1)
        color = torch.argmax(probs, dim=1).item()
    return {"guess": pred, "color": color}
