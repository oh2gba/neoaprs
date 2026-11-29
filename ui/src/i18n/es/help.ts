import type { help as en } from "@/i18n/en/help";
import type { Message } from "@/i18n/message";

export const help: Readonly<Record<keyof typeof en, Message>> = {
  "help.close": "Cerrar",
  "help.copy": "Copiar",
  "help.copied": "Copiado",
  "help.me": "Esta estación",
  "help.picture.object":
    "Un mapa con tu estación en el coche y dos objetos que envías, un repetidor con su frecuencia y un punto de encuentro; ambos aparecen en los mapas de otras dos estaciones.",
  "help.picture.bulletin":
    "Una estación envía un boletín, BLN1, y el mismo mensaje aparece en el tablón de otras tres estaciones.",
  "help.picture.bulletingroup":
    "Una estación envía un boletín de grupo, BLN3HAMS, a tres estaciones: las dos que muestran el grupo HAMS lo ponen en su tablón, la tercera ha elegido otros grupos, lo escucha y no muestra nada.",
  "help.picture.beacon":
    "Tu estación envía su posición una y otra vez, con un reloj entre las balizas, y aparece en el mapa de los demás.",
  "help.picture.path":
    "Tu paquete va de tu coche a un digipeater de relleno, WIDE1-1, y luego a uno de área amplia, WIDE2-1: dos saltos antes de que las demás estaciones lo escuchen.",
  "help.picture.status":
    "Tu texto de estado corto, QRV 145.500, aparece en el mapa de las demás estaciones bajo tu indicativo.",
  "help.picture.range":
    "Un digipeater con su círculo de alcance: las estaciones dentro del círculo se escuchan a través de él, las de fuera no.",
  "help.picture.request":
    "Una estación pide info local y tu estación responde con el objeto, que de otro modo no se envía.",
  "help.picture.ssid":
    "Un indicativo, YOURCALL, para tres estaciones: el simple es una casa, -9 un coche, -10 un iGate.",
  "help.picture.symbol":
    "Una selección de símbolos con el coche elegido, y el coche en el mapa de otra estación bajo tu indicativo.",
  "help.picture.network":
    "El ordenador que ejecuta NeoAPRS, conectado por la red a un teléfono, una tableta y un portátil que abren su página.",
  "help.picture.accesskey": "Una clave escrita una vez en un teléfono, que luego se queda con la sesión iniciada.",
  "help.picture.igate":
    "El paquete de un coche va por radio a un iGate, que lo pasa a internet, APRS-IS, y también al revés.",
  "help.picture.radius":
    "Un mapa con la estación en el centro: el mapa detallado llega hasta el círculo a su alrededor, el mapa mundial al resto.",
  "help.picture.position":
    "Una estación fija que se queda en su sitio, y una estación con GPS que se mueve, con sus balizas a lo largo del recorrido.",
  "help.picture.digipeater":
    "Un coche que no alcanza directamente el digipeater de área amplia pide WIDE1-1 y tu estación lo repite; el digipeater de área amplia toma el WIDE2-1 que queda.",
  "help.picture.logs": "Un archivo de registro que va adjunto en un correo.",
  "help.picture.beaconoff":
    "Con la baliza apagada el reloj no envía nada, las balizas de la línea de tiempo están vacías; pulsar el botón envía una de todos modos.",
  "help.picture.internet":
    "Las estaciones que APRS-IS tiene dentro del radio del mapa llegan de la nube a tu mapa, en un solo sentido; nada vuelve.",
  "help.picture.channels":
    "Una estación oída por radio, con ondas, lleva la etiqueta de la radio que la oyó, Packet; una que llegó de la nube, APRS-IS, tiene un contorno punteado y su propia etiqueta.",
  "help.picture.mercury":
    "Tu estación y otra lejana, muy separadas; la señal sube y vuelve a bajar entre ellas: solo una estación con el mismo módem la oye.",
  "help.picture.scope":
    "Una estación lejana transmite; la cascada muestra su trama como un bloque en la banda marcada, lo más reciente arriba, y la barra del nivel de recepción queda en su rango bueno.",
  "help.picture.tworadios":
    "Tu estación con dos radios: la radio packet llega al coche y al digipeater cercanos a ras del suelo, la radio Mercury llega a una estación lejana con la señal que sube y vuelve a bajar.",
  "help.picture.gated":
    "Tres caminos por los que un paquete llega a tu radio: directo desde una estación, por un digipeater, y desde Internet por un iGate, el que esta casilla omite.",
  "help.picture.dummy":
    "Estaciones inventadas en un marco discontinuo responden a tu estación, y lo que esta envía no sale: las ondas están tachadas.",
  "help.picture.notifications":
    "Llega un mensaje de una estación y este dispositivo reproduce un sonido, el altavoz, y muestra una notificación, la tarjeta.",
  "help.picture.encrypt":
    "Dos estaciones se dan sus claves. Entonces nuestro mensaje cifrado lo lee la estación que tiene la clave, mientras que una tercera que lo oye solo ve el candado.",
  "help.picture.qru":
    "Tu estación pide info local, y una estación servidora responde con objetos, un repetidor y un evento, que aparecen en tu mapa.",
  "help.not_copied": "No copiado",

  "help.install.label": "Aplicación",
  "help.install.title": "Abrir NeoAPRS en una ventana propia, con un icono",
  "help.install.button": "Instalar aplicación",

  "help.https.label": "Instalar el certificado",
  "help.https.download": "Descargar certificado",
  "help.https.for_device": "para",
  "help.https.fingerprint": "Huella",
  "help.https.or_just": "O simplemente {link} y continúa pese al aviso.",
  "help.https.open_secure": "abre la página segura",
  "help.https.install_title": "Instalar el certificado en un dispositivo",

  "help.cert.android1":
    "Abre Ajustes → Seguridad → Cifrado y credenciales → Instalar un certificado → Certificado de CA (o busca “certificado de CA” en los ajustes).",
  "help.cert.android2": "Toca “Instalar de todos modos” y elige {file} en Descargas.",
  "help.cert.android3": "Abre otra vez la página segura.",
  "help.cert.ios1": "Abre esta página en Safari, toca Descargar certificado y Permitir.",
  "help.cert.ios2": "Abre Ajustes → Perfil descargado → Instalar.",
  "help.cert.ios3":
    "Abre Ajustes → General → Información → Ajustes de confianza de certificados y activa “NeoAPRS local CA”.",
  "help.cert.windows1": "Abre {file} → Instalar certificado → Usuario actual o Equipo local → Siguiente.",
  "help.cert.windows2":
    "Elige “Colocar todos los certificados en el siguiente almacén” → Examinar → Entidades de certificación raíz de confianza → Siguiente → Finalizar.",
  "help.cert.windows3": "Reinicia el navegador.",
  "help.cert.mac1": "Abre Acceso a Llaveros e importa {file} en el llavero Sistema (Archivo → Importar ítems).",
  "help.cert.mac2": "Haz doble clic en “NeoAPRS local CA”, abre Confiar y elige Confiar siempre.",
  "help.cert.mac3": "Reinicia el navegador.",
  "help.cert.linux1": "Abre Configuración → Privacidad y seguridad → Seguridad → Administrar certificados → Entidades.",
  "help.cert.linux2":
    "Haz clic en Importar, elige {file} y marca “Confiar en este certificado para identificar sitios web”.",
  "help.cert.linux3": "Reinicia el navegador.",
  "help.cert.firefox1": "Abre Ajustes → Privacidad & Seguridad → Certificados → Ver certificados → Autoridades.",
  "help.cert.firefox2": "Haz clic en Importar, elige {file} y marca “Confiar en esta CA para identificar sitios web”.",

  "help.popup.title": "Activar las notificaciones",
  "help.popup.title_in": "Activar las notificaciones en {browser}",
  "help.popup.secure_page": "Abre la página segura: {link}",
  "help.popup.remove_warning": "Quitar el aviso del navegador",
  "help.popup.keep_http": "O seguir con http",
  "help.popup.firefox1":
    "Abre una pestaña nueva, escribe {config}, pulsa Intro y haz clic en “Aceptar el riesgo y continuar”.",
  "help.popup.firefox2": "Busca {key}.",
  "help.popup.firefox3a": "Si no está, elige “Cadena” y haz clic en “+”. Escribe esto y haz clic en la marca:",
  "help.popup.firefox3b": "Si ya tiene texto, añade una coma y esto al final.",
  "help.popup.chromium1": "Abre una pestaña nueva y pega esto en la barra de direcciones:",
  "help.popup.chromium2": "En el cuadro escribe esto y pon la opción de al lado en “Enabled”:",
  "help.popup.chromium3": "Haz clic en “Relaunch” abajo.",
  "help.popup.back": "Vuelve aquí y {reload}",
  "help.popup.reload": "Recarga",
  "help.popup.phone":
    "Los teléfonos solo muestran notificaciones en páginas https, y esta no lo es. El sonido y el aviso en la pestaña funcionan aquí.",
  "help.popup.other":
    "Este navegador no permite activar las notificaciones para esta dirección. El sonido y el aviso en la pestaña funcionan aquí. Firefox, Chrome y Edge en un ordenador sí pueden.",
  "help.popup.still": "Si la notificación sigue sin aparecer",
  "help.popup.flatpak":
    "Firefox instalado como Flatpak (KDE) necesita estos dos comandos en un terminal, y después reiniciar Firefox:",

  "help.update.title": "NeoAPRS {version} está disponible",
  "help.update.installed": "Tienes NeoAPRS {version}",
  "help.update.news": "Novedades",
  "help.update.news_link": "Novedades de la {version}",
  "help.update.news_loading": "Obteniendo las novedades…",
  "help.update.news_failed": "No se pudieron obtener las novedades; la página de la versión las tiene:",
  "help.update.notes_title": "Novedades de NeoAPRS {version}",
  "help.update.notes_since": "Desde NeoAPRS {version}",
  "help.update.updated": "Actualizado a NeoAPRS {version}",
  "help.update.now": "Actualizar ahora",
  "help.update.retry": "Reintentar",
  "help.update.cancel": "Cancelar",
  "help.update.downloading": "Descargando… {percent} %",
  "help.update.downloading_size": "Descargando… {mb} MB",
  "help.update.verifying": "Comprobando la descarga…",
  "help.update.installing": "Instalando…",
  "help.update.restarting": "NeoAPRS se reinicia en un momento",
  "help.update.restarting_installer": "Instalando… NeoAPRS se reinicia en un momento",
  "help.update.reconnecting": "NeoAPRS se está reiniciando",
  "help.update.problem.download":
    "No se pudo descargar la actualización. Vuelve a intentarlo o descárgala desde la página del proyecto.",
  "help.update.problem.unverified":
    "No se pudo comprobar esta actualización, así que no se instaló nada. Descárgala desde la página del proyecto.",
  "help.update.problem.checksum":
    "La descarga no es el archivo de la versión publicada: se borró y no se instaló nada. Vuelve a intentarlo.",
  "help.update.problem.install": "No se pudo instalar la actualización. Actualiza a mano.",
  "help.update.problem.no_restart":
    "La actualización está instalada, pero NeoAPRS no se reinició. Cierra NeoAPRS y vuelve a abrirlo.",
  "help.update.by_hand": "O actualiza a mano",
  "help.update.steps": "Cómo actualizar",
  "help.update.restart_service": "Reiniciar el servicio",
  "help.update.restart": "Cerrar NeoAPRS y volver a abrirlo",
  "help.update.win.download": "Descargar el instalador",
  "help.update.win.run": "Ejecútalo. Tus ajustes y mensajes se conservan.",
  "help.update.win.restart": "Al terminar, NeoAPRS se vuelve a abrir.",
  "help.update.appimage.download": "Descargar la nueva AppImage",
  "help.update.appimage.executable": "Hacerla ejecutable (en las propiedades del archivo, o en una terminal)",
  "help.update.appimage.start": "Cerrar NeoAPRS y abrir el archivo nuevo en lugar del viejo",
  "help.update.appimage.service": "Un servicio abre el archivo viejo: ejecuta esto una vez en la carpeta del nuevo",
  "help.update.appimage.delete_old": "Después borra el archivo viejo, {name}",
  "help.update.deb.download": "Descargar el paquete",
  "help.update.deb.download_here": "Descargar el paquete para tu equipo desde la página de la versión",
  "help.update.deb.install": "Instalarlo desde la carpeta donde lo descargaste (pide tu contraseña)",
  "help.update.deb.service": "El servicio se reinicia solo. Si aún muestra la versión vieja:",
  "help.update.container.new_image":
    "Un contenedor se actualiza con una imagen nueva: tus ajustes y mensajes se quedan en su volumen de datos",
  "help.update.container.compose": "Iniciado con un archivo compose: en su carpeta",
  "help.update.container.run":
    "Iniciado con docker run: descarga la imagen, luego elimina el contenedor y ejecuta la misma línea otra vez",
  "help.update.macos.download": "Descargar la nueva app",
  "help.update.macos.replace":
    "Cerrar NeoAPRS, abrir la descarga y arrastrar NeoAPRS a Aplicaciones en lugar de la antigua",
  "help.update.macos.start": "Abrir NeoAPRS de nuevo desde Aplicaciones",
  "help.update.source.pull": "En la carpeta del clon",
  "help.update.source.sync": "Poner el entorno al día",
  "help.update.release_page": "Obtener la versión nueva en la página de la versión",
};
