"""Preguntar a la IA con la clave del usuario: OpenAI, Grok o Anthropic.

Lo que use la app (resumir, extraer datos de una imagen, clasificar...) pasa
por aqui: `preguntar(conf, sistema, texto)` con la configuracion que devuelve
`ai_keys.config(db, user)`. OpenAI y Grok hablan la misma API de chat;
Anthropic va con su SDK oficial.
"""

from __future__ import annotations

import base64

import anthropic
import httpx

from app.services.ai_keys import BASES_COMPATIBLES, AiConfig

TIEMPO_MAXIMO = 120
# Con estos modelos de Anthropic se pide, ademas, que si uno rechaza la
# peticion la haga otro (fallbacks del servidor)
CON_FALLBACK = {"claude-opus-5-5", "claude-opus-5", "claude-fable-5-2", "claude-fable-5-1", "claude-sonnet-5-5"}


class IaError(RuntimeError):
    """Un fallo que se le puede explicar al usuario."""


def preguntar(
    conf: AiConfig,
    sistema: str,
    texto: str,
    imagen: bytes | None = None,
    tipo_imagen: str = "image/png",
    json: bool = False,
) -> str:
    """La respuesta en texto. Con `json`, se pide JSON valido (el texto que
    vuelve se lee con json.loads)."""
    if conf.provider == "anthropic":
        return _anthropic(conf, sistema, texto, imagen, tipo_imagen, json)
    return _compatible_openai(conf, sistema, texto, imagen, tipo_imagen, json)


def _compatible_openai(conf: AiConfig, sistema: str, texto: str, imagen: bytes | None, tipo: str, json: bool) -> str:
    contenido: list[dict] = [{"type": "text", "text": texto}]
    if imagen is not None:
        url = f"data:{tipo};base64,{base64.b64encode(imagen).decode('ascii')}"
        contenido.append({"type": "image_url", "image_url": {"url": url}})
    cuerpo: dict = {
        "model": conf.model,
        "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": contenido}],
    }
    if json:
        cuerpo["response_format"] = {"type": "json_object"}
    try:
        r = httpx.post(
            f"{BASES_COMPATIBLES[conf.provider]}/chat/completions",
            headers={"Authorization": f"Bearer {conf.api_key}"},
            json=cuerpo,
            timeout=TIEMPO_MAXIMO,
        )
    except httpx.HTTPError as exc:
        raise IaError(f"No se pudo contactar con {conf.nombre}.") from exc
    if r.status_code in (401, 403):
        raise IaError(f"{conf.nombre} no acepta tu clave. Revísala en Mi cuenta.")
    if r.status_code == 429:
        raise IaError(f"{conf.nombre} ha rechazado la petición por cuota o límite de uso.")
    if r.status_code == 404:
        raise IaError(f"Tu cuenta de {conf.nombre} no tiene el modelo «{conf.model}».")
    if r.status_code >= 400:
        raise IaError(f"{conf.nombre} ha devuelto un error ({r.status_code}).")
    try:
        return r.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise IaError(f"{conf.nombre} no ha devuelto un resultado legible.") from exc


def _explicar(exc: anthropic.APIError, modelo: str) -> IaError:
    if isinstance(exc, anthropic.AuthenticationError):
        return IaError("Anthropic no acepta tu clave. Revísala en Mi cuenta.")
    if isinstance(exc, anthropic.PermissionDeniedError):
        return IaError("Tu clave de Anthropic no tiene permiso para esto.")
    if isinstance(exc, anthropic.NotFoundError):
        return IaError(f"Tu cuenta de Anthropic no tiene el modelo «{modelo}».")
    if isinstance(exc, anthropic.RateLimitError):
        return IaError("Anthropic ha rechazado la petición por límite de uso.")
    if isinstance(exc, anthropic.BadRequestError):
        return IaError(f"Anthropic ha rechazado la petición: {exc.message[:200]}")
    if isinstance(exc, anthropic.APIStatusError):
        return IaError(f"Anthropic ha devuelto un error ({exc.status_code}).")
    if isinstance(exc, anthropic.APIConnectionError):
        return IaError("No se pudo contactar con Anthropic.")
    return IaError("Anthropic ha fallado.")


def comprobar_anthropic(api_key: str, modelo: str) -> None:
    """Que la clave vale y tiene el modelo, sin gastar nada."""
    try:
        anthropic.Anthropic(api_key=api_key, timeout=20, max_retries=1).models.retrieve(modelo)
    except anthropic.APIError as exc:
        raise _explicar(exc, modelo) from exc


def _anthropic(conf: AiConfig, sistema: str, texto: str, imagen: bytes | None, tipo: str, json: bool) -> str:
    contenido: list[dict] = []
    if imagen is not None:
        contenido.append({
            "type": "image",
            "source": {"type": "base64", "media_type": tipo, "data": base64.standard_b64encode(imagen).decode("ascii")},
        })
    contenido.append({"type": "text", "text": texto + ("\n\nResponde solo con JSON valido." if json else "")})
    params: dict = {
        "model": conf.model,
        "max_tokens": 16000,
        "system": sistema,
        "messages": [{"role": "user", "content": contenido}],
    }
    cliente = anthropic.Anthropic(api_key=conf.api_key, timeout=TIEMPO_MAXIMO, max_retries=1)
    try:
        if conf.model in CON_FALLBACK:
            r = cliente.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **params)
        else:
            r = cliente.messages.create(**params)
    except anthropic.APIError as exc:
        raise _explicar(exc, conf.model) from exc
    if r.stop_reason == "refusal":
        raise IaError("Claude no ha querido responder a esto.")
    return "".join(b.text for b in r.content if b.type == "text")
