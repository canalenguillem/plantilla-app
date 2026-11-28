package es.enguillem.plantilla.api

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class LoginIn(val username: String, val password: String)

@Serializable
data class RefreshIn(@SerialName("refresh_token") val refreshToken: String)

/** Con la cabecera X-Cliente: app el servidor devuelve tambien el token de
 *  renovacion (la web lo recibe en una cookie). */
@Serializable
data class TokenPair(
    @SerialName("access_token") val accessToken: String,
    @SerialName("refresh_token") val refreshToken: String,
)

@Serializable
data class Usuario(val id: Int, val username: String, val role: String, val menus: List<String> = emptyList())

@Serializable
data class Nota(val id: Int, val titulo: String, val texto: String = "")

@Serializable
data class NotaIn(val titulo: String, val texto: String = "")

@Serializable
data class ErrorApi(val detail: kotlinx.serialization.json.JsonElement? = null)
