
"""Optional OpenAI-compatible model adapter. Demo mode works without an API key."""
import json
import os
import time
from dotenv import load_dotenv
load_dotenv(override=True)

class LLMClient:
    def __init__(self):
        self.provider = os.getenv("LLM_PROVIDER", "openai").strip().lower()
        provider_settings = {
            "openai": ("OPENAI_API_KEY", "OPENAI_MODEL", "gpt-4o-mini", None),
            "gemini": (
                "GEMINI_API_KEY",
                "GEMINI_MODEL",
                "gemini-3.8-flash",
                "https://generativelanguage.googleapis.com/v1beta/openai/",
            ),
            "groq": (
                "GROQ_API_KEY",
                "GROQ_MODEL",
                "openai/gpt-oss-20b",
                "https://api.groq.com/openai/v1",
            ),
        }
        if self.provider not in provider_settings:
            raise ValueError(
                f"Unsupported LLM_PROVIDER '{self.provider}'. "
                "Choose openai, gemini, or groq."
            )
        key_name, model_name, default_model, default_base_url = provider_settings[self.provider]
        self.api_key = os.getenv(key_name, "").strip()
        self.model = os.getenv(model_name, default_model).strip()
        self.base_url = os.getenv("LLM_BASE_URL", default_base_url)
        self.client = None
        self.vision_client = None
        self.vision_model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()
        self.gemini_fallback_models = [
            model.strip()
            for model in os.getenv(
                "GEMINI_FALLBACK_MODELS",
                "gemini-3.8-flash,gemini-3.7-flash,gemini-3.6-flash",
            ).split(",")
            if model.strip()
        ]
        if self.api_key:
            try:
                from openai import OpenAI
                client_args = {"api_key": self.api_key}
                if self.base_url:
                    client_args["base_url"] = self.base_url
                self.client = OpenAI(**client_args)
            except Exception:
                self.client = None
        if self.provider != "gemini":
            gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
            if gemini_key:
                try:
                    from openai import OpenAI
                    self.vision_client = OpenAI(
                        api_key=gemini_key,
                        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
                    )
                except Exception:
                    self.vision_client = None

    @property
    def live(self):
        return self.client is not None

    def complete_json(self, system_prompt, user_prompt, image_bytes=None, image_mime="image/png"):
        if not self.live:
            raise RuntimeError("No usable provider API key. Configure the selected provider in .env.")
        client = self.client
        model = self.model
        if image_bytes and self.provider != "gemini":
            if self.vision_client is None:
                raise RuntimeError(
                    "Image evaluation requires a Gemini API key. Add GEMINI_API_KEY to .env "
                    "or remove the uploaded image."
                )
            client = self.vision_client
            model = self.vision_model
        content = [{"type": "text", "text": user_prompt}]
        if image_bytes:
            import base64
            encoded = base64.b64encode(image_bytes).decode("utf-8")
            content.append({"type": "image_url", "image_url": {
                "url": f"data:{image_mime};base64,{encoded}"
            }})
        models = [model]
        if client is self.client and self.provider == "gemini":
            models.extend(self.gemini_fallback_models)
        elif client is self.vision_client:
            models.extend(self.gemini_fallback_models)

        response = None
        last_error = None
        for candidate in dict.fromkeys(models):
            try:
                response = client.chat.completions.create(
                    model=candidate,
                    temperature=0.1,
                    response_format={"type": "json_object"},
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": content}
                    ],
                )
                break
            except Exception as error:
                last_error = error
                status_code = getattr(error, "status_code", None)
                if status_code not in {404, 429, 500, 502, 503, 504}:
                    raise
                time.sleep(0.5)

        if response is None:
            raise RuntimeError(
                "Gemini is temporarily unavailable across the configured models. "
                "Please retry shortly or choose another provider in .env."
            ) from last_error
        text = response.choices[0].message.content or "{}"
        return json.loads(text)

def clamp_score(value, maximum):
    try:
        return round(max(0.0, min(float(maximum), float(value))), 2)
    except (TypeError, ValueError):
        return 0.0
