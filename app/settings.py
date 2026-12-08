import os
from collections.abc import Mapping
from dataclasses import asdict, dataclass

from app.profiles import PROFILE_NAMES, optimized_profile, read_profiles

CONFIG = read_profiles()
DEFAULTS = CONFIG["defaults"]
DEFAULT_PROFILE = CONFIG[DEFAULTS["profile"]]
QUANTIZATIONS = ("UD-IQ2_M", "UD-IQ3_XXS", "UD-IQ4_XS")
PERFORMANCE_OVERRIDES = ("GPU_LAYERS", "CONTEXT", "THREADS", "BATCH", "MICROBATCH", "FIT_MARGIN", "MTP", "KV_TYPE", "REASONING")


def parse_bool(value: str) -> bool:
    if value.lower() not in ("true", "false", "1", "0", "on", "off"):
        raise ValueError("MTP must be true or false.")

    return value.lower() in ("true", "1", "on")


@dataclass(frozen=True)
class Settings:
    quant: str = DEFAULTS["quant"]
    port: int = DEFAULTS["port"]
    profile: str = DEFAULTS["profile"]
    context: int = DEFAULT_PROFILE["context"]
    threads: int | str = DEFAULT_PROFILE["threads"]
    batch: int = DEFAULT_PROFILE["batch"]
    microbatch: int = DEFAULT_PROFILE["microbatch"]
    margin: int = DEFAULT_PROFILE["margin"]
    max_tokens: int = DEFAULT_PROFILE["max_tokens"]
    temperature: float = DEFAULTS["temperature"]
    reasoning: str = DEFAULTS["reasoning"]
    mtp: bool = DEFAULT_PROFILE["mtp"]
    kv_type: str = DEFAULT_PROFILE["kv_type"]
    model: str = "qwen4"
    gpu_layers: int | None = None

    def __post_init__(self) -> None:
        if self.model not in ("qwen4", "small") or self.quant not in (QUANTIZATIONS if self.model == "qwen4" else ("Q4_K_M",)) or self.profile not in PROFILE_NAMES:
            raise ValueError("Unsupported quantization or profile.")

        if not 1024 <= self.port <= 65535 or not 1024 <= self.context <= 131072 or (self.threads != "auto" and (type(self.threads) is not int or not 1 <= self.threads <= 64)):
            raise ValueError("Invalid PORT, CONTEXT or THREADS.")

        if not 1 <= self.microbatch <= self.batch <= 4096 or self.margin < 2048 or not 0 < self.max_tokens < self.context or not 0 <= self.temperature <= 2:
            raise ValueError("Invalid batch, FIT_MARGIN, MAX_TOKENS or TEMPERATURE.")

        if self.gpu_layers is not None and not 0 <= self.gpu_layers <= 999:
            raise ValueError("GPU_LAYERS must be between 0 and 999.")

        if self.model == "small" and self.mtp:
            raise ValueError("The small model does not support MTP.")

        if self.reasoning not in ("on", "off", "auto") or self.kv_type not in ("f16", "q8_0") or type(self.mtp) is not bool:
            raise ValueError("Invalid REASONING, KV_TYPE or MTP.")

    @classmethod
    def from_environment(cls, profile: str | None = None, *, overrides: bool = True, environment: Mapping[str, str] | None = None) -> "Settings":
        environment = os.environ if environment is None else environment
        name = profile or environment.get("PROFILE", DEFAULTS["profile"])
        model = environment.get("MODEL", "qwen4")
        if model not in ("qwen4", "small"):
            raise ValueError(f"Unknown model: {model}")

        quant = environment.get("QUANT", DEFAULTS["quant"] if model == "qwen4" else "Q4_K_M")
        if quant not in (QUANTIZATIONS if model == "qwen4" else ("Q4_K_M",)):
            raise ValueError(f"Unsupported quantization: {quant}")

        if name == "auto":
            if any(environment.get(key) is not None for key in PERFORMANCE_OVERRIDES):
                raise ValueError("Auto profile cannot use performance overrides. Run uv run main.py optimize or choose a named profile.")

            name = optimized_profile(quant)

        if name not in PROFILE_NAMES:
            raise ValueError(f"Unknown profile: {name}")

        values = dict(CONFIG[name])
        values.update(profile=name, model=model, quant=quant, port=int(environment.get("PORT", str(DEFAULTS["port"]))), temperature=DEFAULTS["temperature"], reasoning=DEFAULTS["reasoning"])
        if model == "small":
            values.update(mtp=False, kv_type="f16")
        if overrides:
            converters = {
                "GPU_LAYERS": ("gpu_layers", int),
                "CONTEXT": ("context", int),
                "THREADS": ("threads", lambda value: value if value == "auto" else int(value)),
                "BATCH": ("batch", int),
                "MICROBATCH": ("microbatch", int),
                "FIT_MARGIN": ("margin", int),
                "MAX_TOKENS": ("max_tokens", int),
                "TEMPERATURE": ("temperature", float),
                "REASONING": ("reasoning", str),
                "MTP": ("mtp", parse_bool),
                "KV_TYPE": ("kv_type", str),
            }
            for variable, (field, convert) in converters.items():
                if variable in environment:
                    values[field] = convert(environment[variable])

        return cls(**values)

    @property
    def alias(self) -> str:
        return "qwen4" if self.model == "qwen4" else "qwen-coder"

    def server_settings(self) -> dict:
        return {key: value for key, value in asdict(self).items() if key not in ("max_tokens", "temperature")}
