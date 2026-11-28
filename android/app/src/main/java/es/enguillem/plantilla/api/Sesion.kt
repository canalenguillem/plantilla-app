package es.enguillem.plantilla.api

import android.content.Context
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

/** Los tokens, guardados en el movil para no pedir la contraseña cada vez.
 *  El de acceso dura un cuarto de hora y se renueva solo con el otro. */
class Sesion(context: Context) {
    private val prefs = context.getSharedPreferences("sesion", Context.MODE_PRIVATE)

    private val _conectada = MutableStateFlow(prefs.getString(REFRESH, null) != null)
    val conectada: StateFlow<Boolean> = _conectada

    val acceso: String? get() = prefs.getString(ACCESO, null)
    val renovacion: String? get() = prefs.getString(REFRESH, null)

    fun guardar(par: TokenPair) {
        prefs.edit().putString(ACCESO, par.accessToken).putString(REFRESH, par.refreshToken).apply()
        _conectada.value = true
    }

    fun cerrar() {
        prefs.edit().clear().apply()
        _conectada.value = false
    }

    private companion object {
        const val ACCESO = "acceso"
        const val REFRESH = "refresh"
    }
}
