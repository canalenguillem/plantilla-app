package es.enguillem.plantilla

import android.app.Application
import es.enguillem.plantilla.api.Api
import es.enguillem.plantilla.api.Sesion

/** Lo que comparten las pantallas: la sesion y la API. */
class App : Application() {
    lateinit var sesion: Sesion
        private set
    lateinit var api: Api
        private set

    override fun onCreate() {
        super.onCreate()
        sesion = Sesion(this)
        api = Api(sesion)
    }
}
