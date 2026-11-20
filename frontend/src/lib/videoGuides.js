/** Textos de ayuda de los menús de vídeo (ventana «?» y guion de cada panel). */

const ENGINE = {
    title: "Motor",
    text: "Aquí se usa Wan 2.2 5B, el único motor de este modo instalado en tu equipo.",
    dos: ["Céntrate en la foto y el prompt: es lo que cambia el resultado"],
    donts: ["Usar LoRA de Wan 14B aquí: no hacen efecto"],
};

const I2V_ENGINE = {
    title: "Motor",
    text: "Rápido (Wan 5B) tarda unos minutos por clip. Calidad (Wan 14B) da más detalle y movimiento más natural, pero tarda varias veces más.",
    dos: [
        "Prueba la idea con Rápido y repite con Calidad cuando te guste",
        "Con Calidad usa 512p y 5 s. En 8 GB un clip tarda alrededor de una hora",
        "Cada motor tiene sus LoRA: al cambiar de motor se quita el LoRA elegido",
    ],
    donts: [
        "Calidad a 720p o con muchos clips: tarda muchísimo en 8 GB",
        "Mezclar LoRA de 5B con el motor Calidad (o al revés)",
    ],
};

const RESOLUTION = {
    title: "Resolución",
    text: "Tamaño del vídeo. Con 8 GB de gráfica, 512p es lo seguro.",
    dos: ["512p es el tamaño real: si eliges 384p el motor lo sube a 512"],
    donts: ["720p con vídeo largo: tarda mucho y puede quedarse sin memoria"],
};

const ADVANCED = {
    title: "Opciones avanzadas",
    text: "Solo para retocar. Si no sabes qué poner, déjalo en Auto.",
    dos: [
        "LoRA de vídeo: solo salen los que encajan con Wan 2.2 5B",
        "UNet en Auto: Génesis elige el modelo correcto",
    ],
    donts: [
        "Buscar aquí el LoRA de edad: el age_slider es de foto y en vídeo no hace nada",
        "Poner un UNet de 14B a mano: con 8 GB va muy lento o falla",
    ],
};

export const I2V_GUIDES = {
    image: {
        title: "Imagen origen",
        text: "La foto es el primer fotograma del vídeo.",
        dos: [
            "Foto nítida, con buena luz y una sola escena",
            "Vídeo largo: una foto por clip, en orden (la 1 arranca el clip 1)",
            "Foto vertical: deja Aspecto en Auto",
        ],
        donts: [
            "Collages, capturas con texto o marcos",
            "Fotos pequeñas o borrosas",
            "Más fotos que clips: las que sobran no se usan",
        ],
    },
    prompt: {
        title: "Prompt del vídeo",
        text: "Escribe qué debe pasar. La foto ya está puesta.",
        dos: [
            "Una acción por clip: «gira la cabeza hacia la cámara y sonríe»",
            "Di la cámara: «plano fijo», «acercamiento lento»",
            "Frases cortas",
        ],
        donts: [
            "Describir otra vez toda la foto",
            "Muchas acciones en 3–5 s: se mezclan y se deforma",
            "Pedir otra persona u otro lugar: el vídeo sigue a la foto",
            "Una mamada o una corrida con la polla lejos de la boca en la foto: el clip no la inventa. Que en la foto ya esté en los labios",
        ],
    },
    duration: {
        title: "Duración",
        text: "Segundos de cada clip.",
        dos: ["3 s para probar, 5 s cuando ya te guste", "Para más tiempo usa Vídeo largo"],
        donts: ["Esperar más de 5 s en un clip: el modelo local no da más"],
    },
    chain: {
        title: "Vídeo largo",
        text: "Hace varios clips seguidos y los une. Cada clip empieza en el último fotograma del anterior.",
        dos: [
            "Prueba antes con 2 clips",
            "Cada clip con una acción que continúe la anterior",
            "Misma ropa y lugar en todos los clips",
        ],
        donts: [
            "10 clips a la primera: cada clip tarda lo mismo que un vídeo normal",
            "Saltos bruscos entre clips (de día a noche, otro sitio)",
        ],
    },
    engine: I2V_ENGINE,
    aspect: {
        title: "Aspecto",
        text: "Forma del vídeo.",
        dos: ["Auto: usa la forma de tu foto"],
        donts: ["Forzar 16:9 con una foto vertical: recorta la cabeza o los pies"],
    },
    resolution: RESOLUTION,

    advanced: ADVANCED,
};

export const T2V_GUIDES = {
    scenes: {
        title: "Escenas",
        text: "Sin foto: el vídeo sale solo del texto.",
        dos: [
            "Quién, qué hace, dónde, luz y cámara, en ese orden",
            "Una escena basta para un clip",
        ],
        donts: [
            "Varias escenas esperando un vídeo largo: en local se juntan en un solo clip",
            "Caras concretas: sin foto no puede copiar a nadie",
        ],
    },
    duration: {
        title: "Duración / escena",
        text: "Segundos del clip.",
        dos: ["3 s para probar, 5 s para el bueno"],
        donts: ["Esperar minutos: para eso usa Imagen → Vídeo con Vídeo largo"],
    },
    engine: ENGINE,
    resolution: RESOLUTION,

    advanced: ADVANCED,
};

export const EXTEND_GUIDES = {
    clip: {
        title: "Clip origen",
        text: "El vídeo que quieres alargar. La continuación sale de su último fotograma.",
        dos: ["MP4 que termine con la imagen limpia y quieta"],
        donts: ["Clips que acaban en negro, fundido o desenfoque"],
    },
    prompt: {
        title: "Continuación",
        text: "Qué pasa después del final del clip.",
        dos: ["Sigue la acción que ya se ve", "Añade +3 s o +5 s"],
        donts: ["Cambiar de escena o de persona: se nota el corte"],
    },
    engine: ENGINE,
};

export const I2V_SCRIPT = {
    title: "Guion: cómo sacar un buen vídeo",
    steps: [
        "Elige primero qué quieres: mover la foto, o meter a alguien.",
        "Mover: una acción, 3 o 5 s, 512p, motor Rápido.",
        "Meter a alguien: 5 s por clip, motor Calidad. En esta gráfica cada clip tarda cerca de una hora.",
        "Varios clips: pulsa 4 o 5 en Vídeo largo, o escríbelo en el prompt («cinco clips»).",
    ],
    dos: [
        "Acciones lentas y simples",
        "Misma ropa, luz y lugar en todos los clips",
        "Probar corto antes de lanzar 10 clips",
    ],
    donts: [
        "Collages, texto o fotos borrosas",
        "Prompts larguísimos con muchas acciones",
        "720p con muchos clips en una gráfica de 8 GB",
    ],
};

export const T2V_SCRIPT = {
    title: "Guion: cómo sacar un buen vídeo desde texto",
    steps: [
        "Escribe quién sale, qué hace y dónde.",
        "Añade la luz y la cámara: «luz de tarde, plano fijo».",
        "Genera 3 s a 384p para probar.",
        "Si quieres un vídeo largo, guarda un fotograma y usa Imagen → Vídeo.",
    ],
    dos: ["Una escena clara", "Movimientos lentos"],
    donts: ["Varias escenas esperando que se encadenen", "Pedir la cara de una persona concreta"],
};

export const MOTION_GUIDES = {
    photo: {
        title: "Foto del personaje",
        text: "Quién sale en el vídeo. Será el primer fotograma: su cara, ropa y fondo se mantienen.",
        dos: ["Cuerpo entero o medio cuerpo, nítido", "Encuadre parecido al del vídeo de movimiento"],
        donts: ["Primer plano de cara si el vídeo es de cuerpo entero", "Collages o fotos borrosas"],
    },
    video: {
        title: "Vídeo de movimiento",
        text: "De este vídeo solo se copia el movimiento (el esqueleto o los contornos), no la persona ni el fondo.",
        dos: ["Una sola persona, bien visible y entera", "Cámara quieta y movimiento claro"],
        donts: ["Varias personas o gente que sale del plano", "Cortes de cámara dentro del clip"],
    },
    control: {
        title: "Qué se copia",
        text: "Pose copia el esqueleto (brazos, piernas, cabeza): sirve para bailes y gestos. Contornos copia las formas del vídeo entero: más fiel pero arrastra también la silueta y el fondo.",
        dos: ["Pose para personas", "Contornos para objetos, cámara o escenas"],
        donts: ["Contornos si la persona del vídeo tiene otro cuerpo o ropa muy distinta"],
    },
    prompt: {
        title: "Descripción",
        text: "Describe la escena y la luz. El movimiento ya lo pone el vídeo.",
        dos: ["«mujer con vestido rojo bailando en un salón, luz cálida»"],
        donts: ["Describir otro movimiento distinto al del vídeo"],
    },
    engine: {
        title: "Motor",
        text: "Wan 2.2 Fun Control 5B en tu ComfyUI. Unos 8 minutos por 3 s a 512p en una gráfica de 8 GB (4–5 a 384p).",
        dos: ["Probar con 3 s a 384p o 512p"],
        donts: ["720p en 8 GB: puede quedarse sin memoria"],
    },
};

export const MOTION_SCRIPT = {
    title: "Guion: cómo copiar un movimiento",
    steps: [
        "Sube la foto de quien quieres que se mueva.",
        "Sube un vídeo corto con el movimiento (un baile, un gesto, un paseo).",
        "Elige Pose para personas o Contornos para otras cosas.",
        "Describe la escena y genera 3 s a 512p.",
    ],
    dos: ["Foto y vídeo con el mismo encuadre", "Movimientos claros de una sola persona"],
    donts: ["Vídeos con cortes o varias personas", "Usar fotos de personas reales sin su permiso"],
};

export const EXTEND_SCRIPT = {
    title: "Guion: cómo alargar un clip",
    steps: [
        "Sube el MP4 que quieres continuar.",
        "Escribe qué pasa justo después.",
        "Elige +3 s o +5 s y pulsa Extender.",
        "Repite con el resultado para alargar más.",
    ],
    dos: ["Continuar la misma acción"],
    donts: ["Clips que acaban en negro o fundido", "Cambiar de escena de golpe"],
};
