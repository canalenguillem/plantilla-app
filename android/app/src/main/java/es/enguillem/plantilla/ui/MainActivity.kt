package es.enguillem.plantilla.ui

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import es.enguillem.plantilla.App
import es.enguillem.plantilla.R
import es.enguillem.plantilla.api.Api
import es.enguillem.plantilla.api.Nota
import kotlinx.coroutines.launch

// Los colores de la web (frontend/src/styles.css)
private val Colores = darkColorScheme(
    primary = Color(0xFF6F5CFF),
    background = Color(0xFF0E1116),
    surface = Color(0xFF161B22),
    onBackground = Color(0xFFE6EDF3),
    onSurface = Color(0xFFE6EDF3),
)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val app = application as App
        setContent {
            MaterialTheme(colorScheme = Colores) {
                Surface(Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
                    val conectada by app.sesion.conectada.collectAsState()
                    Column(Modifier.safeDrawingPadding().padding(16.dp)) {
                        if (conectada) PantallaNotas(app.api) else PantallaEntrar(app.api)
                    }
                }
            }
        }
    }
}

@Composable
private fun PantallaEntrar(api: Api) {
    var usuario by remember { mutableStateOf("") }
    var clave by remember { mutableStateOf("") }
    var error by remember { mutableStateOf<String?>(null) }
    var enviando by remember { mutableStateOf(false) }
    val alcance = rememberCoroutineScope()

    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text(stringResource(R.string.app_name), style = MaterialTheme.typography.headlineMedium)
        error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
        OutlinedTextField(usuario, { usuario = it }, label = { Text("Usuario o correo") }, singleLine = true, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(
            clave, { clave = it }, label = { Text("Contraseña") }, singleLine = true,
            visualTransformation = PasswordVisualTransformation(),
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
            modifier = Modifier.fillMaxWidth(),
        )
        Button(
            enabled = !enviando && usuario.isNotBlank() && clave.isNotEmpty(),
            onClick = {
                enviando = true
                error = null
                alcance.launch {
                    try {
                        api.entrar(usuario.trim(), clave)
                    } catch (e: Exception) {
                        error = e.message ?: "No se pudo entrar."
                    } finally {
                        enviando = false
                    }
                }
            },
            modifier = Modifier.fillMaxWidth(),
        ) { Text(if (enviando) "Entrando…" else "Entrar") }
    }
}

/** El ejemplo: la lista de notas del usuario, como en la web. */
@Composable
private fun PantallaNotas(api: Api) {
    var notas by remember { mutableStateOf<List<Nota>?>(null) }
    var error by remember { mutableStateOf<String?>(null) }
    var titulo by remember { mutableStateOf("") }
    val alcance = rememberCoroutineScope()

    suspend fun cargar() {
        try {
            notas = api.notas()
        } catch (e: Exception) {
            error = e.message
        }
    }
    LaunchedEffect(Unit) { cargar() }

    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text("Notas", style = MaterialTheme.typography.headlineMedium)
            TextButton(onClick = { alcance.launch { api.salir() } }) { Text("Salir") }
        }
        error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedTextField(titulo, { titulo = it }, label = { Text("Nueva nota") }, singleLine = true, modifier = Modifier.weight(1f))
            Button(enabled = titulo.isNotBlank(), onClick = {
                alcance.launch {
                    runCatching { api.crearNota(titulo.trim(), "") }.onFailure { error = it.message }
                    titulo = ""
                    cargar()
                }
            }) { Text("Añadir") }
        }
        when (val lista = notas) {
            null -> Text("Cargando…")
            else -> if (lista.isEmpty()) {
                Text("Todavía no hay notas.")
            } else {
                LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(lista, key = { it.id }) { n ->
                        Card(Modifier.fillMaxWidth()) {
                            Row(Modifier.padding(12.dp).fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                                Column(Modifier.weight(1f)) {
                                    Text(n.titulo, style = MaterialTheme.typography.titleMedium)
                                    if (n.texto.isNotBlank()) Text(n.texto)
                                }
                                TextButton(onClick = { alcance.launch { runCatching { api.borrarNota(n.id) }; cargar() } }) { Text("Borrar") }
                            }
                        }
                    }
                }
            }
        }
    }
}
