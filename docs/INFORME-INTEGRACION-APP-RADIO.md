# Informe de integración para la app de Radio Maranata

Este documento resume la información disponible en la web actual para que el agente/desarrollador de la app móvil pueda integrar los datos de radio y la información institucional mínima de la iglesia.

## 1. Objetivo

La app móvil ya existe en otro repositorio y necesita consumir datos reales de la radio y datos informativos de la iglesia. Este documento indica qué información existe, desde dónde consumirla, qué respuestas esperar y qué credenciales no deben colocarse en la app cliente.

## 2. Dominio base de producción

```txt
https://manantialdeavivamiento.com
```

Para desarrollo local de la web:

```txt
http://localhost:3000
```

Si el puerto `3000` está ocupado, Next.js puede levantar en otro puerto (`3001`, `3002`, etc.).

## 3. Radio: configuración principal

### Nombre público de la radio

```txt
Radio Maranata
```

### Dial

```txt
89.3 FM
```

### Stream directo de audio

```txt
https://azuracast-dquna-u78781.vm.elestio.app/listen/maranata/radio.mp3
```

Este es el stream que debe reproducir la app.

### Servidor AzuraCast

```txt
https://azuracast-dquna-u78781.vm.elestio.app
```

### Station shortcode

```txt
maranata
```

## 4. Endpoints que ya expone la web

La app debería consumir preferentemente los endpoints propios de la web, no directamente la API privada de AzuraCast. Así se evita exponer API keys dentro de la app móvil.

### 4.1 Now playing / canción actual / historial

```txt
GET https://manantialdeavivamiento.com/api/radio/now-playing
```

Uso:

- saber si la radio está online,
- obtener canción actual,
- obtener artista,
- obtener artwork si AzuraCast lo entrega,
- obtener historial reciente,
- obtener cantidad simple de oyentes.

Respuesta esperada:

```ts
type NowPlayingResponse = {
  isOnline: boolean;
  listenersCount: number;
  currentSong: {
    id: string;
    title: string;
    artist: string;
    text: string;
    art: string | null;
  } | null;
  history: Array<{
    id: string;
    playedAt: number;
    song: {
      id: string;
      title: string;
      artist: string;
      text: string;
      art: string | null;
    };
  }>;
};
```

Notas:

- `playedAt` viene como timestamp Unix en segundos.
- `currentSong.title` tiene prioridad para mostrar título.
- Si `title` viene vacío, usar `currentSong.text` como fallback.
- `art` puede ser `null` o una URL de imagen.

### 4.2 Oyentes y ubicaciones

```txt
GET https://manantialdeavivamiento.com/api/radio/listeners
```

Uso:

- obtener cantidad total de oyentes conectados,
- obtener ubicaciones disponibles de oyentes,
- mostrar ciudades, países o regiones.

Respuesta esperada:

```ts
type ListenersResponse = {
  totalListeners: number;
  locations: Array<{
    city: string;
    region: string;
    country: string;
    connectedTime: number;
  }>;
};
```

Notas:

- Las ubicaciones dependen de lo que devuelva AzuraCast.
- Puede venir `locations: []` aunque haya oyentes.
- La app debe soportar `totalListeners: 0` sin romper la UI.

## 5. Endpoints directos de AzuraCast

Estos endpoints existen, pero se recomienda que la app consuma la API de la web cuando sea posible.

### 5.1 Now playing público de AzuraCast

```txt
GET https://azuracast-dquna-u78781.vm.elestio.app/api/nowplaying/maranata
```

No requiere API key.

Incluye datos como:

- estado online,
- canción actual,
- oyentes actuales,
- historial,
- estado live de locutor si AzuraCast lo reporta.

### 5.2 Listeners detallados de AzuraCast

```txt
GET https://azuracast-dquna-u78781.vm.elestio.app/api/station/maranata/listeners
```

Requiere:

```http
Authorization: Bearer AZURACAST_API_KEY
```

No colocar `AZURACAST_API_KEY` en la app móvil. Si la app necesita ubicaciones, debe consumir:

```txt
https://manantialdeavivamiento.com/api/radio/listeners
```

## 6. Variables y claves necesarias

### 6.1 Variables públicas que puede conocer la app

```env
PUBLIC_API_BASE_URL=https://manantialdeavivamiento.com
RADIO_STREAM_URL=https://azuracast-dquna-u78781.vm.elestio.app/listen/maranata/radio.mp3
RADIO_NOW_PLAYING_ENDPOINT=/api/radio/now-playing
RADIO_LISTENERS_ENDPOINT=/api/radio/listeners
```

Estas variables pueden vivir en el repo de la app móvil porque no son secretas.

### 6.2 Variables privadas que NO deben ir en la app

```env
AZURACAST_API_KEY=...
GOOGLE_SHEET_ID=...
YOUTUBE_API_KEY=...
RESEND_API_KEY=...
RESEND_FROM_EMAIL=...
```

Estas deben vivir únicamente en servidor: Render, `.env.local` de la web, backend privado o secret manager.

## 7. Frecuencia de polling recomendada

Para la app móvil:

```txt
now-playing: cada 15 segundos
listeners: cada 30 segundos
```

Evitar polling excesivo para no gastar batería ni cargar innecesariamente el servidor.

## 8. Manejo de errores recomendado

La app debe soportar:

- `currentSong: null`,
- `history: []`,
- `locations: []`,
- caída temporal de AzuraCast,
- caída temporal de la API de la web,
- timeout de red,
- stream de audio indisponible.

Fallbacks sugeridos:

```txt
Título: Transmisión en vivo
Artista: Radio Maranata
Oyentes: 0 o texto oculto
Ubicación: no mostrar si no hay datos
```

## 9. Información institucional disponible para la sección Iglesia

Estos datos existen hoy en la web mediante `getChurchInfo()` en `lib/data.ts`.

### 9.1 Identidad

```txt
Nombre completo: Ministerio Manantial de Avivamiento
Nombre corto: Manantial de Avivamiento
Auditorio: Auditorio Manantial de Avivamiento
Nota histórica: Conocido en el barrio de Lugano como el "Ex Cine Progreso"
```

### 9.2 Dirección

```txt
Av. Riestra 5651, Villa Lugano, Ciudad Autónoma de Buenos Aires
```

### 9.3 Maps query

```txt
Av. Riestra 5651, Villa Lugano, CABA
```

URL sugerida para abrir mapa:

```txt
https://maps.google.com/?q=Av.%20Riestra%205651%2C%20Villa%20Lugano%2C%20CABA
```

### 9.4 Contacto general

```txt
Teléfono: +54 11 2799-4682
Email: depende del valor cargado en Google Sheets; si no hay email válido, la web usa "-".
```

### 9.5 Pedido de oración

```txt
Texto: ¿Necesitás que oremos por vos o por tu familia? Escribinos o llamanos, con toda confianza.
Móvil: +54 9 11 2799-4682
WhatsApp: https://wa.me/5491127994682
```

### 9.6 Redes y canales oficiales

```txt
Instagram: https://www.instagram.com/manantialavivamiento/
YouTube: https://www.youtube.com/@ManantialdeAvivamiento
Facebook: https://www.facebook.com/mavivamiento
TikTok: https://www.tiktok.com/@manantialavivamiento
WhatsApp Channel: https://whatsapp.com/channel/0029VaakItABqbr5DFewW12c
```

### 9.7 Radio

```txt
Radio: Radio Maranata
Dial: 89.3 FM
Transmisión principal de culto: Domingos 19:30 h
```

### 9.8 Historia, visión y misión

```txt
Historia título: Del cine de barrio a casa de fe
Historia texto: Durante años, este edificio reunió vecinos para compartir historias. Hoy sigue siendo un lugar de encuentro: una casa de fe, comunidad y esperanza para Villa Lugano.
Visión: Alcanzar cada generación con el amor y la Palabra de Dios.
Misión: Formar discípulos a través de la adoración, la enseñanza, la comunidad y el servicio.
Valores: Fe genuina | Familia | Servicio | Excelencia | Comunidad
Frase comunitaria: Una fe que se vive en comunidad, sirviendo a las personas y al barrio que nos rodea.
```

## 10. Sección Iglesia recomendada para la app

Como la app es solo de radio, la sección de iglesia debe ser acotada.

Contenido recomendado:

1. Nombre de la iglesia.
2. Dirección.
3. Botón “Cómo llegar”.
4. Pedido de oración / WhatsApp.
5. Redes oficiales.
6. Breve frase institucional.
7. Botón para abrir YouTube o WhatsApp Channel.

No conviene replicar toda la web institucional dentro de la app.

## 11. Endpoint institucional recomendado

Actualmente la web no tiene un endpoint público específico para la información de iglesia. Para que la app no copie datos manualmente, se recomienda crear:

```txt
GET https://manantialdeavivamiento.com/api/iglesia
```

Respuesta sugerida:

```ts
type ChurchInfoResponse = {
  name: string;
  shortName: string;
  auditoriumName: string;
  historicNote: string;
  address: string;
  mapsQuery: string;
  phone: string;
  email: string;
  radioName: string;
  radioDialFm: string;
  liveServiceSchedule: string;
  social: {
    instagram: string;
    youtube: string;
    facebook: string;
    tiktok: string;
  };
  whatsappChannelUrl: string;
  prayerRequest: {
    intro: string;
    mobile: string;
    landline: string;
    whatsappLink: string;
  };
  about: {
    historyTitle: string;
    historyText: string;
    vision: string;
    mission: string;
    values: string[];
    communityStatement: string;
  };
};
```

Hasta que ese endpoint exista, el agente de la app puede cargar esta información como configuración estática, pero eso duplicaría datos.

## 12. Config recomendado para la app

```ts
export const RADIO_APP_CONFIG = {
  apiBaseUrl: "https://manantialdeavivamiento.com",
  streamUrl: "https://azuracast-dquna-u78781.vm.elestio.app/listen/maranata/radio.mp3",
  endpoints: {
    nowPlaying: "/api/radio/now-playing",
    listeners: "/api/radio/listeners",
    churchInfo: "/api/iglesia", // recomendado crear en esta web
  },
  polling: {
    nowPlayingMs: 15000,
    listenersMs: 30000,
  },
};
```

## 13. Resumen para el agente de la app

La app debe consumir:

```txt
GET https://manantialdeavivamiento.com/api/radio/now-playing
GET https://manantialdeavivamiento.com/api/radio/listeners
```

Debe reproducir:

```txt
https://azuracast-dquna-u78781.vm.elestio.app/listen/maranata/radio.mp3
```

Debe solicitar al backend/web, si se implementa:

```txt
GET https://manantialdeavivamiento.com/api/iglesia
```

No debe incluir secretos como:

```txt
AZURACAST_API_KEY
GOOGLE_SHEET_ID
YOUTUBE_API_KEY
RESEND_API_KEY
```

## 14. Pendiente recomendado en esta web

Crear un endpoint público y seguro:

```txt
app/api/iglesia/route.ts
```

para que la app móvil pueda consumir la información institucional sin duplicarla.
