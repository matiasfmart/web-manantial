# Proveedores y accesos del proyecto

Mapa de "dónde está cada cosa": dominio, hosting, email, radio, YouTube y Google
Sheets. Armado revisando el código real del repositorio (`render.yaml`,
`lib/data.ts`, `lib/sheets.ts`, `app/api/contacto/route.ts`) y el historial de
esta conversación — no es una lista de memoria.

**Este documento no contiene contraseñas ni API keys reales.** Esas viven
únicamente en:

- `.env.local` (solo en tu máquina — está en `.gitignore`, nunca se sube a git)
- El panel **Environment** del servicio en Render (producción)
- El panel de AzuraCast (cuenta de administrador, streamer y API key — ver sección 6)
- El archivo de configuración exportado de BUTT (ver sección 7)

Si perdés una key, no está guardada en ningún otro lado: hay que entrar al panel
del proveedor correspondiente y generar una nueva.

---

## 1. Repositorio de código

- **Repositorio:** `github.com/matiasfmart/web-manantial`
- **Rama que se despliega a producción:** `develop`
  (confirmado por Render en despliegues anteriores durante esta conversación).
- **Rama `master`:** existe pero está desactualizada, no es la fuente de producción.

## 2. Hosting (Render)

- **Proveedor:** Render.com
- **Servicio:** `iglesia-manantial-web` (definido en [render.yaml](../render.yaml))
- **Plan:** `free`
- **Build command:** `npm install && npm run build`
- **Start command:** `npm run start`
- **Auto-deploy:** habilitado (cada push a la rama conectada dispara un deploy)
- **Login de la cuenta de Render:** "Continuar con GitHub" (cuenta `@matiasfmart`).
  Nota: el login con GitHub toma el email primario configurado en esa cuenta de
  GitHub (no es un email institucional aparte) — ver la nota al final del
  documento.
- **Variables de entorno declaradas** (todas `sync: false`, o sea: se cargan
  manualmente en el dashboard de Render, no viven en el repo):
  - `GOOGLE_SHEET_ID`
  - `RESEND_API_KEY`
  - `RESEND_FROM_EMAIL`
  - `YOUTUBE_API_KEY`
  - `AZURACAST_API_KEY` *(solo si se consumen datos autenticados de AzuraCast —
    ver sección 6.6; hoy no hace falta para el "now playing" público)*

⚠️ **Dónde administrar:** entrar a [render.com](https://render.com), loguearse
con la cuenta que se usó para crear el servicio, y buscar `iglesia-manantial-web`
en el dashboard. Ahí está la sección "Environment" con las variables de arriba.

## 3. Dominio

- **Dominio de producción confirmado:** `manantialdeavivamiento.com`
- **Registrador y DNS:** **Cloudflare**. Ahí se compró/administra el dominio y ahí
  viven los registros DNS (el registro que apunta a Render, y los registros TXT/DKIM
  que verifican el dominio en Resend — ver sección 4).
- **Login de la cuenta de Cloudflare:** "Continuar con GitHub" (cuenta de GitHub
  `@matiasfmart`). Ver nota sobre login con GitHub al final del documento.
- **Nota importante:** durante esta conversación se detectó que
  `iglesiamanantial.org` existe pero **no es el sitio real** — redirige a un
  formulario de Google no relacionado. No confundir ambos dominios.
- **Dónde administrar:** [dash.cloudflare.com](https://dash.cloudflare.com) →
  loguearse con la cuenta que administra el dominio → sección "DNS" para ver/editar
  los registros, y "Domain Registration" para renovación y datos de compra.

## 4. Envío de email (formulario de contacto)

- **Proveedor:** Resend (resend.com)
- **Login de la cuenta de Resend:** "Continuar con GitHub" (cuenta `@matiasfmart`).
- **Para qué se usa exactamente:** el formulario de [Contacto](../app/contacto/page.tsx)
  no manda el mail directo desde el navegador (eso no es posible ni seguro). En
  su lugar, el formulario llama a la ruta propia del sitio
  [app/api/contacto/route.ts](../app/api/contacto/route.ts), y esa ruta —del lado
  del servidor, con la API key privada— le pide a Resend que envíe el email real
  hacia la casilla institucional (`churchInfo.email`), con el email de quien
  escribió el formulario como "reply-to" (para poder responderle directo).
- **Por qué hizo falta el paso "raro" con Cloudflare:** Resend, por defecto,
  solo permite mandar emails desde un remitente de pruebas
  (`onboarding@resend.dev`), que además **solo entrega al mismo email con el
  que te registraste en Resend** — no sirve para producción real. Para poder
  enviar como `oficina@manantialdeavivamiento.com` (remitente real, que le
  llega a cualquier destinatario), Resend exige **verificar que sos dueño del
  dominio**: te pide agregar un conjunto de registros DNS (típicamente SPF,
  DKIM y a veces un registro de verificación aparte) en el proveedor de DNS del
  dominio — que en este caso es **Cloudflare** (ver sección 3). Una vez que esos
  registros se agregaron en Cloudflare y Resend los detectó, el dominio quedó
  verificado y se pudo usar como remitente real.
- **Estado actual confirmado:** ya está configurado con el remitente real del
  dominio (no el de pruebas) — o sea, el paso de verificación en Cloudflare ya
  se completó en su momento.
- **Variables necesarias:**
  - `RESEND_API_KEY`: API key generada desde el dashboard de Resend.
  - `RESEND_FROM_EMAIL`: remitente verificado (`oficina@manantialdeavivamiento.com`).
    Si esta variable faltara, el código cae automáticamente al remitente de
    pruebas `onboarding@resend.dev`.
- **Si hay que volver a verificar el dominio en el futuro** (por ejemplo, si se
  migra de Cloudflare a otro proveedor de DNS): entrar a Resend → "Domains" →
  el dominio en cuestión, ahí Resend muestra exactamente qué registros DNS
  espera; esos registros se cargan en la sección "DNS" de Cloudflare.
- **Dónde administrar:** [resend.com](https://resend.com) → tu cuenta → API Keys
  / Domains.

## 5. Servidor de streaming (Elestio)

Elestio es la capa de infraestructura donde corre AzuraCast (sección 6). Se usa
solo para tocar el servidor en sí; el uso diario de la radio se hace directo en
AzuraCast.

- **Proveedor:** Elestio ([dash.elest.io](https://dash.elest.io)), que aloja la VM en Netcup.
- **Servicio:** `azuracast-dquna` (proyecto `default-project`)
- **Plan:** `MEDIUM-2C-4G` (2 CPU, 4 GB RAM, 60 GB de disco)
- **Región:** Alemania, Nuremberg (Netcup). Ver limitación de latencia en la sección 9.
- **Costo:** prepago por crédito, descontado por hora (aprox. USD 0,022/hr, unos
  USD 16 por mes con el servicio encendido las 24 hs). No es una suscripción fija.
- **Tráfico incluido:** 20 TB por mes. Para una radio de este tamaño no debería
  alcanzarse. Se puede monitorear en el panel del servicio, pestaña de uso de
  ancho de banda.
- **Login de la cuenta de Elestio:** cuenta personal del administrador (ver notas privadas).

⚠️ **Puntos críticos:**

- **Crédito:** si el saldo llega a cero, el servicio se detiene. Mantener crédito
  cargado o activar la recarga automática. El trial inicial es de pocos días.
- **Termination protection:** en Overview del servicio hay un switch (viene
  desactivado). Dejarlo activado para evitar borrados accidentales.
- **Apagar no es eliminar:** un servicio apagado sigue cobrando. Solo eliminarlo
  detiene el cobro.
- **Dónde administrar:** Elestio → el servicio → Overview (plan, crédito, IP,
  terminal), Backups, Metrics y Domains.

## 6. Radio en vivo (AzuraCast)

Reemplaza a Zeno.fm como servidor de streaming (ver sección 6.9 sobre Zeno.fm).

### 6.1 Datos de la instancia

- **Software:** AzuraCast, corriendo sobre el servicio de Elestio (sección 5).
- **Panel de administración:** `https://azuracast-dquna-u78781.vm.elestio.app`
- **Estación:** nombre `maranata`, shortcode `maranata`, descripción "radio maranata fm 89.3"
- **Zona horaria de la estación:** Argentina/Buenos Aires
- **Página pública de la radio:** `https://azuracast-dquna-u78781.vm.elestio.app/public/maranata`
- **Login del panel:** cuenta de administrador creada en el primer ingreso. Las
  credenciales iniciales se ven en Elestio, en Overview → "Display Admin UI".

### 6.2 URL de reproducción y calidad

- **URL del stream (la que usa el reproductor de la web):**
  `https://azuracast-dquna-u78781.vm.elestio.app/listen/maranata/radio.mp3`
- **Mount point público:** `/radio.mp3`, 192 kbps, MP3, marcado como default.
  Se ve en Broadcasting → Mount Points.
- **Importante:** este mount es donde escuchan los oyentes. **No** es donde se
  conecta el estudio para transmitir (ver 6.3).

### 6.3 Conexión del estudio (streamer/DJ)

El audio del estudio entra a AzuraCast a través de una cuenta de streamer, con
conexión Icecast en un puerto propio y mount `/`.

- **Cuenta:** usuario `maranata`, creada en Live Streaming → Streamer/DJ Accounts.
- **Contraseña:** la define quien crea la cuenta. AzuraCast no la vuelve a mostrar. Si
  se pierde, se entra a esa cuenta con Edit y se pone una nueva.
- **Datos de conexión (servidor, puerto, mount):** están juntos en Live Streaming →
  Streamer/DJ Accounts, panel derecho "Connection Information". No se repiten acá
  a propósito (ver nota de seguridad al final).
- **Requisito:** para que la cuenta funcione, "Allow Streamers / DJs" tiene que
  estar activado en Edit Station Settings → pestaña Streamers/DJs.
- Después de crear o cambiar streamers, aplicar con Broadcasting → Restart Broadcasting.

### 6.4 Calidad de audio

- La calidad la define la configuración del mount y de BUTT, no el plan del
  servidor. Formato actual: MP3, 192 kbps, CBR, 44100 Hz, estéreo.
- BUTT y el mount deberían coincidir en bitrate. Si se cambia uno, actualizar el
  otro (y el "Display Name" del mount en AzuraCast).
- Referencia de capacidad: con 192 kbps, los 20 TB mensuales alcanzan para unos
  300 oyentes simultáneos sostenidos las 24 hs. Con 320 kbps, unos 190.

### 6.5 Configuración recomendada de la estación

- Public Pages: activado. On-Demand Streaming: desactivado.
- System Settings: "Use Web Proxy for Radio" activado (necesario para servir el
  stream por HTTPS); "High-Performance Now Playing" desactivado.
- **Custom Fallback File** (Broadcasting → Custom Fallback File): subir un audio
  propio (aunque sea silencio). Sin esto, cuando no hay señal suena el mensaje
  por defecto de AzuraCast en inglés.
- **GeoIP:** viene una base gratuita integrada. La cuenta de MaxMind es
  opcional y solo mejora la precisión a nivel ciudad.

### 6.6 APIs disponibles para la web

- **Pública, sin autenticación (now playing):**
  `GET https://azuracast-dquna-u78781.vm.elestio.app/api/nowplaying/maranata`
  Devuelve estado online, oyentes actuales, si hay streamer en vivo (`live.is_live`)
  y la canción actual (`now_playing.song`).
- **Con API Key (reportes y detalle de oyentes):** requiere header
  `X-API-Key`. La key se genera desde el perfil del usuario en AzuraCast (clic en
  el email, arriba a la derecha), no desde la sección Administration. Se muestra
  una sola vez al crearla. Hay que consumirla solo desde el servidor (ruta API de
  Next.js), nunca desde el navegador. Los endpoints de reportes son internos y
  pueden cambiar entre versiones.

### 6.7 Metadata de canciones (qué está sonando)

Flujo en la PC del estudio:

1. **ZaraRadio** escribe la canción actual en `CurrentSong.txt` cada vez que cambia el tema.
2. El **Panel del Operador** (`panel_operador_radio.py`) copia ese texto a un
   archivo intermedio. En modo programa, el operador escribe el nombre del
   programa y ese texto reemplaza al de ZaraRadio hasta que vuelve a modo música.
3. **BUTT** lee el archivo intermedio (pestaña Stream → "Actualizar nombre de
   canción desde archivo") y lo manda a AzuraCast junto con el audio.

Los operadores solo usan el panel; no tocan BUTT. El script no vive en este
repositorio: guardarlo junto con la copia de seguridad de BUTT (sección 7).

- **Nombres de archivo de YouTube:** los temas descargados de YouTube o de
  conversores conservan el nombre largo del archivo como título. Conviene
  renombrarlos a `Artista - Título.mp3` antes de cargarlos a ZaraRadio.

### 6.8 Recuperación si se pierde la configuración de BUTT

BUTT no guarda respaldo por sí solo. Para no rehacer todo a mano:

1. Con BUTT funcionando, en Principal → Configuración apretar **Guardar** y luego
   **Exportar...** (por ejemplo `butt-radio-maranata.cfg`).
2. Guardar una copia **fuera de la PC del estudio** (nube o carpeta compartida).
   El archivo incluye la contraseña del streamer, así que no va al repositorio.
3. Si se pierde la configuración, se restaura con **Importar...**.

Si hay que reconstruirla a mano (Principal → Servidor → Agregar): tipo Icecast,
dirección del servidor de AzuraCast, el puerto y mount de "Connection Information"
(6.3), usuario y contraseña del streamer.

Error **"Usuario/Contraseña inválidos"** al conectar: el servidor responde, así que
host y puerto están bien. Revisar, en este orden:

1. Tipo de servidor Icecast (no Shoutcast).
2. Campo "Icecast user" con el usuario del streamer. BUTT trae `source` por defecto.
3. Contraseña: tiene que ser la del streamer, no la de administrador. Si hay
   dudas, ponerle una nueva al streamer en AzuraCast (Edit) y tipearla a mano en
   BUTT, sin copiar y pegar, para descartar espacios de más.

Después de restaurar, volver a activar en la pestaña Stream el archivo de metadata (6.7).

### 6.9 Zeno.fm (proveedor anterior)

- **Mount point:** `wxal9ufxpolvv`
- **URL de reproducción:** `https://stream.zeno.fm/wxal9ufxpolvv` (es la que estaba
  en `churchTechnical.radioStreamUrl`, [lib/data.ts](../lib/data.ts))
- **Metadata pública (sin autenticación):**
  `https://api.zeno.fm/mounts/metadata/subscribe/wxal9ufxpolvv`
- **Estadísticas de oyentes/país:** no eran accesibles por API con ese plan, solo visuales en su dashboard.
- **Credenciales del encoder:** ver panel de Zeno.fm → "Stream Encoder Settings".
  No se documentan acá. Si la contraseña del mount se expuso alguna vez,
  regenerarla desde el panel ("Reset").
- **Estado:** pendiente de confirmar si la suscripción sigue activa (ver sección 10).

### 6.10 Integración con la web

- El reproductor global (`radio-context.tsx`) toma la URL de
  `churchTechnical.radioStreamUrl` en [lib/data.ts](../lib/data.ts). Para usar
  AzuraCast, ese valor debe ser la URL de la sección 6.2.
- El "sonando ahora" hoy sale de una grilla manual (`ProgramacionRadio` /
  `radio-schedule.ts`). Puede reemplazarse por el endpoint público de la 6.6.
- **Badge "Estudio en directo":** ojo, `live.is_live` es `true` mientras BUTT esté
  conectado, sea música de ZaraRadio o un locutor hablando. Como BUTT queda
  conectado todo el día, el badge se mostraría siempre. Para que indique solo
  cuando alguien habla en vivo haría falta que la música corra desde el AutoDJ de
  AzuraCast y BUTT se conecte solo para hablar, o basar el badge en el nombre del
  programa que envía el operador.
- Opcional: versión de baja calidad (segundo mount de 64 a 96 kbps) para móviles.
  AzuraCast no elige solo: lo decide el código de la web.

## 7. YouTube (transmisión de cultos)

- **Canal ID:** `UCBsH_17YGsnfglxEm0Z96Xw`
  (`churchTechnical.youtubeChannelId`, [lib/data.ts](../lib/data.ts))
- **API usada:** YouTube Data API v3 (`videos.list`, `playlistItems.list`,
  `channels.list`) — es la única fuente de verdad para detectar transmisiones
  en vivo (ver [lib/youtube.ts](../lib/youtube.ts)).
- **Variable necesaria:** `YOUTUBE_API_KEY`.
- **Dónde administrar:** [Google Cloud Console](https://console.cloud.google.com)
  → el proyecto donde se generó la API key → "APIs & Services" → "Credentials".
  Ahí también se ve la cuota diaria consumida (10.000 unidades/día por defecto).

## 8. Contenido editable (Google Sheets)

- **Variable necesaria:** `GOOGLE_SHEET_ID` (el ID de la hoja, no una API key —
  el sitio la lee de forma pública vía export CSV, sin autenticación).
- **Guía operativa completa (cómo editar cada pestaña):**
  [docs/GUIA-OPERATIVA-GOOGLE-SHEETS.md](GUIA-OPERATIVA-GOOGLE-SHEETS.md)
- **Requisito:** el Sheet debe estar compartido como "Cualquier persona con el
  enlace puede ver".
- **Cuenta de Google del Sheet:** cuenta institucional de oficina, administrada
  por una persona del equipo (ver notas internas para el contacto). Para
  cualquier cambio de permisos, coordinar con esa persona.
- **Dónde administrar:** buscar el Sheet compartido desde esa cuenta
  institucional, o pedir el link/acceso a quien la administra.

## 9. Limitaciones conocidas

- **Distancia al servidor:** la instancia está en Alemania. Desde Argentina la
  latencia es alta y puede haber cortes en la transmisión, sobre todo con
  bitrate alto. Si aparecen cortes: probar cable en vez de WiFi, subir el buffer
  en BUTT, o bajar temporalmente a 128 kbps para aislar el problema. Si se
  confirma que es la distancia, evaluar migrar a una región más cercana (EEUU o Brasil).
- **Sin CDN:** al contrario de Zeno.fm, todos los oyentes se conectan directo a
  esa VM. Con audiencias grandes o internacionales hay que subir de plan o sumar un CDN.
- **Responsabilidad operativa:** caídas, backups y actualizaciones dependen de nosotros.

## 10. Lo que falta confirmar (pendiente de completar por vos)

- [ ] Cuenta de Google Cloud Console usada para generar la `YOUTUBE_API_KEY`
      (confirmar si es la misma cuenta institucional del Sheet, o una cuenta
      personal distinta).
- [ ] Si la suscripción de Zeno.fm sigue activa o ya se dio de baja.
- [ ] Si `radioStreamUrl` en `lib/data.ts` ya apunta a AzuraCast en producción.
- [ ] Crédito cargado en Elestio y "Termination protection" activado.
- [ ] Copia exportada de la configuración de BUTT guardada fuera de la PC del estudio.
- [ ] Custom Fallback File subido en AzuraCast.
- [ ] Dónde queda guardada la contraseña del streamer (gestor de contraseñas).

**Nota sobre el login con GitHub:** Cloudflare, Render y Resend se manejan los
tres con "Continuar con GitHub" usando la misma cuenta de GitHub. Ese login
toma automáticamente el email primario configurado en esa cuenta de GitHub,
aunque el usuario visible sea el de GitHub. Si en el futuro no se encuentra una
cuenta buscando por email, buscarla por el login de GitHub en su lugar.

**Nota de seguridad:** este archivo es público (vive en el repositorio de
GitHub). A propósito no incluye emails personales, nombres de terceros, ni
datos de encoder/servidor que puedan facilitar un ataque dirigido (por ejemplo,
el puerto y usuario de conexión del estudio, contraseñas o API keys). Si
necesitás un listado con esos detalles completos, guardalo en un documento
privado fuera del repositorio (por ejemplo, un Google Doc compartido solo con el
equipo), no acá.
