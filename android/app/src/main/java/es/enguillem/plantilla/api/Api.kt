package es.enguillem.plantilla.api

import es.enguillem.plantilla.BuildConfig
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.builtins.ListSerializer
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import java.util.concurrent.TimeUnit

class ApiError(mensaje: String) : Exception(mensaje)

/** La misma API que usa la web. El cliente pone el token en cada peticion y,
 *  si ha caducado, lo renueva una vez y repite la peticion. */
class Api(private val sesion: Sesion) {
    private val base = BuildConfig.API_BASE
    private val json = Json { ignoreUnknownKeys = true; explicitNulls = false }
    private val tipoJson = "application/json".toMediaType()

    // Sin token: para entrar y para renovar. X-Cliente: app pide el token de
    // renovacion en la respuesta en vez de en una cookie
    private val simple = OkHttpClient.Builder()
        .connectTimeout(15, TimeUnit.SECONDS)
        .readTimeout(60, TimeUnit.SECONDS)
        .addInterceptor { it.proceed(it.request().newBuilder().header("X-Cliente", "app").build()) }
        .build()

    private val cliente: OkHttpClient = simple.newBuilder()
        .addInterceptor { cadena ->
            val token = sesion.acceso
            val peticion = cadena.request()
            cadena.proceed(if (token != null) peticion.newBuilder().header("Authorization", "Bearer $token").build() else peticion)
        }
        .authenticator { _, respuesta ->
            if (respuesta.priorResponse != null) return@authenticator null
            val usado = respuesta.request.header("Authorization") ?: return@authenticator null
            val nuevo = renovar(usado) ?: return@authenticator null
            respuesta.request.newBuilder().header("Authorization", "Bearer $nuevo").build()
        }
        .build()

    @Synchronized
    private fun renovar(usado: String): String? {
        // Si otra peticion ya lo ha renovado mientras tanto, vale ese
        sesion.acceso?.let { if ("Bearer $it" != usado) return it }
        val refresh = sesion.renovacion ?: return null
        return try {
            simple.newCall(Request.Builder().url("$base/auth/refresh").post(cuerpo(RefreshIn.serializer(), RefreshIn(refresh))).build())
                .execute().use { r ->
                    if (!r.isSuccessful) {
                        if (r.code in 400..499) sesion.cerrar()
                        return null
                    }
                    val par = json.decodeFromString(TokenPair.serializer(), r.body!!.string())
                    sesion.guardar(par)
                    par.accessToken
                }
        } catch (e: Exception) {
            null
        }
    }

    private fun <T> cuerpo(s: kotlinx.serialization.KSerializer<T>, v: T): RequestBody = json.encodeToString(s, v).toRequestBody(tipoJson)

    /** El mensaje de FastAPI: texto, o el primero de una lista de errores. */
    private fun mensaje(r: Response): String {
        val detalle = runCatching { json.decodeFromString(ErrorApi.serializer(), r.body?.string().orEmpty()).detail }.getOrNull()
        return when (detalle) {
            is JsonPrimitive -> detalle.content
            is JsonArray -> ((detalle.firstOrNull() as? JsonObject)?.get("msg") as? JsonPrimitive)?.content
            else -> null
        } ?: "El servidor ha respondido ${r.code}."
    }

    private suspend fun pedir(ruta: String, metodo: String = "GET", body: RequestBody? = null): String = withContext(Dispatchers.IO) {
        cliente.newCall(Request.Builder().url("$base$ruta").method(metodo, body).build()).execute().use { r ->
            if (r.code == 401) {
                sesion.cerrar()
                throw ApiError("La sesión ha caducado. Vuelve a entrar.")
            }
            if (!r.isSuccessful) throw ApiError(mensaje(r))
            r.body?.string().orEmpty()
        }
    }

    suspend fun entrar(usuario: String, clave: String) = withContext(Dispatchers.IO) {
        simple.newCall(Request.Builder().url("$base/auth/login").post(cuerpo(LoginIn.serializer(), LoginIn(usuario, clave))).build())
            .execute().use { r ->
                if (r.code == 401) throw ApiError("Usuario o contraseña incorrectos.")
                if (!r.isSuccessful) throw ApiError(mensaje(r))
                sesion.guardar(json.decodeFromString(TokenPair.serializer(), r.body!!.string()))
            }
    }

    suspend fun salir() = withContext(Dispatchers.IO) {
        sesion.renovacion?.let { refresh ->
            runCatching {
                simple.newCall(Request.Builder().url("$base/auth/logout").post(cuerpo(RefreshIn.serializer(), RefreshIn(refresh))).build()).execute().close()
            }
        }
        sesion.cerrar()
    }

    suspend fun yo(): Usuario = json.decodeFromString(Usuario.serializer(), pedir("/auth/me"))

    suspend fun notas(): List<Nota> = json.decodeFromString(ListSerializer(Nota.serializer()), pedir("/notas"))

    suspend fun crearNota(titulo: String, texto: String): Nota =
        json.decodeFromString(Nota.serializer(), pedir("/notas", "POST", cuerpo(NotaIn.serializer(), NotaIn(titulo, texto))))

    suspend fun borrarNota(id: Int) {
        pedir("/notas/$id", "DELETE")
    }
}
