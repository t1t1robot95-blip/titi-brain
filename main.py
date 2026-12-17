<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <meta name="mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="theme-color" content="#000000">
    <link rel="manifest" href="/manifest.json">
    <link rel="apple-touch-icon" href="/icono.png">
    <title>Titi</title>
    <style>
        html, body {
            background-color: #000000;
            margin: 0; padding: 0;
            width: 100vw; height: 100vh;
            display: flex; justify-content: center; align-items: center;
            overflow: hidden; touch-action: none; user-select: none;
            font-family: monospace;
        }

        #avatar {
            opacity: 0.25;
            transition: opacity 0.6s ease, width 0.45s ease, height 0.45s ease, transform 0.45s ease;
            width: 74vmin; height: 74vmin;
            max-width: 620px; max-height: 620px;
            z-index: 12;
        }

        #avatar.despierto { opacity: 1; }

        #avatar.mini {
            position: fixed;
            right: 18px;
            bottom: 18px;
            width: 105px;
            height: 105px;
            max-width: 105px;
            max-height: 105px;
            opacity: 1;
            z-index: 35;
            transform: none;
            pointer-events: none;
        }

        #panel-siesta {
            position: absolute;
            top: 18px;
            left: 0;
            width: 100%;
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 2px;
            color: #7C9BB3;
            z-index: 10;
            pointer-events: none;
            transition: opacity 0.6s ease;
        }

        #avatar.despierto ~ #panel-siesta,
        body.con-media #panel-siesta { opacity: 0; }

        #reloj-siesta {
            font-size: 30px;
            font-weight: 300;
            letter-spacing: 3px;
            color: #9EC0D8;
        }

        #fecha-siesta {
            font-size: 14px;
            opacity: 0.85;
            letter-spacing: 0.6px;
            color: #7C9BB3;
        }

        #clima-siesta {
            font-size: 13px;
            opacity: 0.85;
            letter-spacing: 0.5px;
            color: #7C9BB3;
        }

        #boton-hablar {
            position: absolute;
            top: 0; left: 0; width: 100%; height: 100%;
            background: transparent;
            border: none;
            z-index: 15;
        }
        body.con-media #boton-hablar {
            z-index: 1;
            pointer-events: none;
        }

        #btn-silencio {
            position: absolute;
            top: 14px;
            right: 16px;
            background: rgba(255,255,255,0.08);
            color: #D3E6F5;
            border: 1px solid rgba(124,155,179,0.45);
            border-radius: 50%;
            width: 44px;
            height: 44px;
            font-size: 20px;
            line-height: 1;
            opacity: 0.55;
            z-index: 50;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: opacity 0.25s ease;
        }
        #btn-silencio:active { opacity: 1; }

        #texto-ayuda {
            color: #A9C7D9;
            position: absolute;
            bottom: 14px;
            font-size: 14px;
            opacity: 0.75;
            z-index: 15;
            text-align: center;
        }

        #estado-extra {
            color: #A9C7D9;
            position: absolute;
            top: 6px;
            left: 0;
            width: 100%;
            font-size: 13px;
            opacity: 0.92;
            z-index: 16;
            text-align: center;
            padding: 0 68px;
            box-sizing: border-box;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        #nieve {
            position: absolute; top: 0; left: 0; width: 100%; height: 100%;
            pointer-events: none; display: none; z-index: 3;
        }
        .copo {
            position: absolute; color: #FFFFFF; font-size: 18px;
            animation: caer linear infinite;
        }
        @keyframes caer {
            0% { transform: translateY(-20px); opacity: 0.9; }
            100% { transform: translateY(100vh); opacity: 0.2; }
        }

        #efectos-navidad {
            position: absolute; inset: 0;
            pointer-events: none; display: none; z-index: 4;
            overflow: hidden;
        }
        .arbol-nav {
            position: absolute;
            bottom: 10%;
            font-size: 46px;
            opacity: 0.55;
            animation: balanceo 3.5s infinite ease-in-out alternate;
        }
        .arbol-nav.izq { left: 6%; }
        .arbol-nav.der { right: 6%; animation-delay: 1.2s; }
        @keyframes balanceo {
            0% { transform: rotate(-3deg) scale(1); }
            100% { transform: rotate(3deg) scale(1.03); }
        }
        .luz-nav {
            position: absolute;
            width: 8px; height: 8px;
            border-radius: 50%;
            opacity: 0.65;
            animation: parpadeoLuz 1.8s infinite alternate ease-in-out;
        }
        @keyframes parpadeoLuz {
            0% { opacity: 0.2; transform: scale(0.8); }
            100% { opacity: 0.85; transform: scale(1.15); }
        }

        #efectos-fiesta {
            position: absolute; inset: 0;
            pointer-events: none; display: none; z-index: 4;
            background: radial-gradient(circle at 20% 30%, rgba(255,0,150,0.16), transparent 45%),
                        radial-gradient(circle at 80% 25%, rgba(0,200,255,0.16), transparent 45%),
                        radial-gradient(circle at 50% 85%, rgba(255,210,0,0.16), transparent 45%);
            animation: pulsoFiesta 1.6s infinite alternate ease-in-out;
        }
        @keyframes pulsoFiesta {
            0% { filter: hue-rotate(0deg) brightness(0.9); }
            100% { filter: hue-rotate(60deg) brightness(1.2); }
        }

        #efectos-roto {
            position: absolute; inset: 0;
            pointer-events: none; display: none; z-index: 6;
            background: repeating-linear-gradient(
                0deg,
                rgba(255,255,255,0.08) 0px,
                rgba(255,255,255,0.08) 2px,
                transparent 2px,
                transparent 6px
            );
            animation: temblorSutil 0.15s infinite;
        }
        @keyframes temblorSutil {
            0% { transform: translate(1px, 0px); }
            50% { transform: translate(-1px, 1px); }
            100% { transform: translate(0px, -1px); }
        }
        #grietas-svg {
            position: absolute; inset: 0;
            width: 100%; height: 100%;
            opacity: 0.35;
        }

        #arcoiris {
            position: absolute; top: 62%; left: 50%; transform: translateX(-50%);
            width: 40px; height: 0; border-radius: 0 0 20px 20px; display: none; z-index: 5;
            background: linear-gradient(to bottom, #ff0000, #ff9900, #ffff00, #00ff00, #0099ff, #6600ff, #ff00cc);
            transition: height 0.5s ease;
        }

        #panel-media {
            position: absolute;
            inset: 4% 8% 14% 8%;
            display: none;
            flex-direction: column;
            justify-content: flex-start;
            align-items: center;
            background: rgba(7, 19, 31, 0.92);
            border: 1px solid rgba(124, 155, 179, 0.35);
            border-radius: 22px;
            z-index: 25;
            padding: 16px;
            box-sizing: border-box;
            text-align: center;
            color: #A9C7D9;
            pointer-events: auto;
        }
        #panel-media.activo { display: flex; }

        #media-titulo {
            font-size: 18px;
            margin-bottom: 8px;
            letter-spacing: 1px;
            color: #D3E6F5;
        }

        #visualizador {
            display: flex;
            align-items: flex-end;
            gap: 7px;
            height: 72px;
            margin-bottom: 8px;
        }
        .barra {
            width: 10px;
            height: 18px;
            background: #5CA8D6;
            border-radius: 5px 5px 2px 2px;
            opacity: 0.85;
            animation: onda 0.9s infinite ease-in-out alternate;
            animation-play-state: paused;
        }
        #panel-media.reproduciendo .barra { animation-play-state: running; }
        .barra:nth-child(2) { animation-delay: 0.1s; }
        .barra:nth-child(3) { animation-delay: 0.2s; }
        .barra:nth-child(4) { animation-delay: 0.3s; }
        .barra:nth-child(5) { animation-delay: 0.15s; }
        .barra:nth-child(6) { animation-delay: 0.25s; }
        .barra:nth-child(7) { animation-delay: 0.35s; }
        .barra:nth-child(8) { animation-delay: 0.05s; }
        @keyframes onda {
            0% { height: 14px; }
            100% { height: 68px; }
        }

        #media-info {
            font-size: 13px;
            opacity: 0.85;
            margin-bottom: 8px;
            min-height: 18px;
        }

        #btn-play-audio {
            display: none;
            margin: 4px 0 8px 0;
            background: #1F6E9A;
            color: #FFFFFF;
            border: none;
            padding: 11px 22px;
            border-radius: 12px;
            font-family: monospace;
            font-size: 16px;
            cursor: pointer;
            z-index: 40;
            pointer-events: auto;
        }

        #yt-frame {
            width: 100%;
            flex: 1;
            min-height: 200px;
            border: none;
            border-radius: 14px;
            display: none;
            background: #000;
            pointer-events: auto;
        }

        #btn-cerrar-media {
            margin-top: 10px;
            background: rgba(255,255,255,0.1);
            color: #D3E6F5;
            border: 1px solid rgba(124,155,179,0.45);
            padding: 9px 18px;
            border-radius: 10px;
            font-family: monospace;
            font-size: 14px;
            cursor: pointer;
            z-index: 40;
        }

        /* Modos del panel media */
        #panel-media.modo-video #visualizador,
        #panel-media.modo-video #btn-play-audio {
            display: none !important;
        }
        #panel-media.modo-video #yt-frame {
            display: block;
        }
        #panel-media.modo-audio #yt-frame {
            display: none;
        }
    </style>
</head>
<body>
    <button id="boton-hablar" aria-label="Hablar con Titi"></button>
    <button id="btn-silencio" aria-label="Detener voz">⏹</button>

    <div id="nieve"></div>
    <div id="efectos-navidad"></div>
    <div id="efectos-fiesta"></div>
    <div id="efectos-roto">
        <svg id="grietas-svg" viewBox="0 0 200 120" preserveAspectRatio="none">
            <polyline points="15,0 38,28 22,55 48,82 30,120" stroke="#9FB8CC" stroke-width="1.2" fill="none"/>
            <polyline points="38,28 70,36 88,18 130,40" stroke="#9FB8CC" stroke-width="1" fill="none"/>
            <polyline points="170,0 152,34 178,62 160,120" stroke="#9FB8CC" stroke-width="1.2" fill="none"/>
            <polyline points="152,34 120,48 104,75" stroke="#9FB8CC" stroke-width="0.9" fill="none"/>
        </svg>
    </div>
    <div id="arcoiris"></div>

    <boop-face
        id="avatar"
        view="2d"
        color="#EDEDED"
        eye-color="#000000"
        background="transparent"
        auto-sleep="false"
        wake-on="interaction">
    </boop-face>

    <div id="panel-media">
        <div id="media-titulo">Música</div>
        <div id="visualizador">
            <div class="barra"></div>
            <div class="barra"></div>
            <div class="barra"></div>
            <div class="barra"></div>
            <div class="barra"></div>
            <div class="barra"></div>
            <div class="barra"></div>
            <div class="barra"></div>
        </div>
        <div id="media-info"></div>
        <button id="btn-play-audio">▶ Reproducir música</button>
        <iframe id="yt-frame"
                allow="autoplay; encrypted-media; picture-in-picture; fullscreen"
                allowfullscreen></iframe>
        <button id="btn-cerrar-media">Cerrar / modo normal</button>
    </div>

    <!-- Orden: Hora -> Fecha -> Clima (sin ubicación) -->
    <div id="panel-siesta">
        <div id="reloj-siesta">--:--</div>
        <div id="fecha-siesta">-- --- ----</div>
        <div id="clima-siesta">Cargando clima...</div>
    </div>

    <div id="estado-extra"></div>
    <div id="texto-ayuda">[ Toca la pantalla para hablar ]</div>

    <audio id="audio-player" preload="none" loop></audio>

    <script type="module" src="https://cdn.jsdelivr.net/npm/boopface@0.10.3/boopface.js"></script>

    <script>
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.register('/sw.js').then(reg => reg.update());
        }

        const avatar = document.getElementById('avatar');
        const boton = document.getElementById('boton-hablar');
        const btnSilencio = document.getElementById('btn-silencio');
        const textoAyuda = document.getElementById('texto-ayuda');
        const estadoExtra = document.getElementById('estado-extra');
        const nieve = document.getElementById('nieve');
        const arcoiris = document.getElementById('arcoiris');

        const efectosNavidad = document.getElementById('efectos-navidad');
        const efectosFiesta = document.getElementById('efectos-fiesta');
        const efectosRoto = document.getElementById('efectos-roto');

        const panelMedia = document.getElementById('panel-media');
        const mediaTitulo = document.getElementById('media-titulo');
        const mediaInfo = document.getElementById('media-info');
        const btnPlayAudio = document.getElementById('btn-play-audio');
        const ytFrame = document.getElementById('yt-frame');
        const btnCerrarMedia = document.getElementById('btn-cerrar-media');
        const audioPlayer = document.getElementById('audio-player');

        const relojSiesta = document.getElementById('reloj-siesta');
        const fechaSiesta = document.getElementById('fecha-siesta');
        const climaSiesta = document.getElementById('clima-siesta');

        let hablando = false;
        let despierto = false;
        let escuchando = false;
        let reconocimiento = null;
        let enExhibicion = false;

        let modoActivo = null;
        let timerModo = null;
        let mediaActiva = false;
        let tipoMediaActual = 'fiesta';

        const TIEMPO_CABEZADA_MS = 45000;
        const TIEMPO_DORMIR_MS = 60000;
        let timerCabezada = null;
        let timerDormir = null;

        const URL_CEREBRO = "https://titi-brain.onrender.com/preguntar";
        const URL_YOUTUBE = "https://titi-brain.onrender.com/youtube?q=";

        // Streams de audio reales (SomaFM)
        const STREAMS = {
            fiesta: "https://ice1.somafm.com/u80s-128-mp3",
            navidad: "https://ice1.somafm.com/xmasinfrisko-128-mp3",
            relax: "https://ice1.somafm.com/groovesalad-128-mp3"
        };

        // ==========================================
        // RELOJ, FECHA Y CLIMA EN MODO SIESTA
        // ==========================================
        function actualizarRelojSiesta() {
            const ahora = new Date();
            const hh = String(ahora.getHours()).padStart(2, '0');
            const mm = String(ahora.getMinutes()).padStart(2, '0');
            relojSiesta.innerText = `${hh}:${mm}`;

            const dias = ['Dom', 'Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb'];
            const meses = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'];
            fechaSiesta.innerText = `${dias[ahora.getDay()]} ${ahora.getDate()} ${meses[ahora.getMonth()]} ${ahora.getFullYear()}`;
        }

        function descripcionClima(codigo) {
            const mapa = {
                0: 'Despejado', 1: 'May. despejado', 2: 'Parcial', 3: 'Nublado',
                45: 'Niebla', 48: 'Niebla helada',
                51: 'Llovizna', 53: 'Llovizna', 55: 'Llovizna',
                61: 'Lluvia ligera', 63: 'Lluvia', 65: 'Lluvia fuerte',
                71: 'Nieve ligera', 73: 'Nieve', 75: 'Nieve fuerte',
                80: 'Chubascos', 81: 'Chubascos', 82: 'Chubascos fuertes',
                95: 'Tormenta', 96: 'Tormenta c/ granizo', 99: 'Tormenta fuerte'
            };
            return mapa[codigo] || 'Variable';
        }

        async function cargarClimaSiesta() {
            try {
                const url = "https://api.open-meteo.com/v1/forecast?latitude=-17.7833&longitude=-63.1821&current_weather=true&timezone=America/La_Paz";
                const resp = await fetch(url);
                const data = await resp.json();
                const cw = data.current_weather;
                if (cw && typeof cw.temperature === 'number') {
                    const temp = Math.round(cw.temperature);
                    const desc = descripcionClima(cw.weathercode);
                    climaSiesta.innerText = `${temp}°C ${desc}`;
                }
            } catch (e) {
                climaSiesta.innerText = 'Sin datos';
            }
        }

        actualizarRelojSiesta();
        setInterval(actualizarRelojSiesta, 15000);
        cargarClimaSiesta();
        setInterval(cargarClimaSiesta, 15 * 60 * 1000);

        // ==========================================
        // BOOPFACE / EMOCIONES
        // ==========================================
        function jugarExpresion(nombre) {
            if (!avatar || typeof avatar.play !== 'function') return;
            try { avatar.play(nombre); } catch (e) {}
        }

        const MAPA_EMOCIONES = {
            'normal': 'idle',
            'feliz': 'success',
            'divertido': 'smug-bounce',
            'sorpresa': 'surprise',
            'amor': 'love',
            'tierno': 'puppy-eyes',
            'enojado': 'angry',
            'alerta': 'angry',
            'triste': 'failure',
            'confundido': 'wary',
            'pensando': 'think',
            'guino': 'wink',
            'presumido': 'smug',
            'saludo': 'wave',
            'reverencia': 'bow',
            'afirmar': 'affirm',
            'negar': 'refuse',
            'inspeccionar': 'inspect',
            'sacudida': 'shake',
            'baile': 'bounce',
            'fiesta': 'bounce',
            'dormido': 'sleep',
            'navidad': 'success',
            'glitch': 'dizzy',
            'bebe': 'puppy-eyes',
            'vomito': 'sneeze'
        };

        const CATALOGO_ANIMACIONES = [
            { nombre: 'idle', frase: 'reposo' },
            { nombre: 'bored', frase: 'aburrido' },
            { nombre: 'input', frase: 'atento' },
            { nombre: 'sleep', frase: 'dormir' },
            { nombre: 'wake', frase: 'despertar' },
            { nombre: 'observe', frase: 'observar' },
            { nombre: 'random', frase: 'aleatorio' },
            { nombre: 'think', frase: 'pensar' },
            { nombre: 'ponder', frase: 'reflexionar' },
            { nombre: 'spin', frase: 'girar' },
            { nombre: 'wrap', frase: 'envolver' },
            { nombre: 'wave', frase: 'saludar' },
            { nombre: 'bloom', frase: 'florecer' },
            { nombre: 'cross', frase: 'cruzar' },
            { nombre: 'shape', frase: 'transformar' },
            { nombre: 'affirm', frase: 'afirmar' },
            { nombre: 'success', frase: 'éxito' },
            { nombre: 'failure', frase: 'fallar' },
            { nombre: 'refuse', frase: 'negar' },
            { nombre: 'inspect', frase: 'inspeccionar' },
            { nombre: 'wary', frase: 'desconfiado' },
            { nombre: 'bow', frase: 'reverencia' },
            { nombre: 'shake', frase: 'sacudir' },
            { nombre: 'love', frase: 'amor' },
            { nombre: 'surprise', frase: 'sorpresa' },
            { nombre: 'angry', frase: 'enojado' },
            { nombre: 'smug', frase: 'presumir' },
            { nombre: 'wink', frase: 'guiño' },
            { nombre: 'dizzy', frase: 'mareado' },
            { nombre: 'bounce', frase: 'bailar' },
            { nombre: 'smug-bounce', frase: 'baile presumido' },
            { nombre: 'fly-left', frase: 'volar izquierda' },
            { nombre: 'fly-right', frase: 'volar derecha' },
            { nombre: 'fly-up', frase: 'volar arriba' },
            { nombre: 'fly-down', frase: 'volar abajo' },
            { nombre: 'sneeze', frase: 'estornudar' },
            { nombre: 'puppy-eyes', frase: 'ojitos tiernos' },
            { nombre: 'doze', frase: 'cabezada' },
            { nombre: 'beat', frase: 'latido' }
        ];

        // ==========================================
        // EFECTOS VISUALES
        // ==========================================
        function limpiarEfectosVisuales() {
            nieve.style.display = 'none';
            efectosNavidad.style.display = 'none';
            efectosFiesta.style.display = 'none';
            efectosRoto.style.display = 'none';
            arcoiris.style.display = 'none';
            arcoiris.style.height = '0px';
        }

        function crearNieve() {
            nieve.innerHTML = '';
            nieve.style.display = 'block';
            for (let i = 0; i < 22; i++) {
                const copo = document.createElement('div');
                copo.className = 'copo';
                copo.innerText = '❄';
                copo.style.left = Math.random() * 100 + '%';
                copo.style.animationDuration = (3 + Math.random() * 4) + 's';
                copo.style.animationDelay = (Math.random() * 3) + 's';
                nieve.appendChild(copo);
            }
        }

        function crearLucesNavidad() {
            efectosNavidad.innerHTML = '<div class="arbol-nav izq">🎄</div><div class="arbol-nav der">🎄</div>';
            const colores = ['#FF4D4D', '#FFD166', '#66FF99', '#4DA6FF'];
            const puntos = [[8,14],[20,10],[82,10],[92,14],[14,78],[86,78],[35,12],[65,12]];
            puntos.forEach((p, idx) => {
                const luz = document.createElement('div');
                luz.className = 'luz-nav';
                luz.style.left = p[0] + '%';
                luz.style.top = p[1] + '%';
                luz.style.backgroundColor = colores[idx % colores.length];
                luz.style.animationDelay = (idx * 0.25) + 's';
                efectosNavidad.appendChild(luz);
            });
            efectosNavidad.style.display = 'block';
        }

        function activarModoNavidad(duracionMs = 60000, conMusica = false) {
            cancelarTimerModo();
            limpiarEfectosVisuales();
            modoActivo = 'navidad';
            crearNieve();
            crearLucesNavidad();
            if (conMusica) {
                reproducirMedia('navidad');
                timerModo = setTimeout(() => {
                    if (modoActivo === 'navidad') restaurarModoNormal();
                }, 600000);
            } else {
                timerModo = setTimeout(() => {
                    if (modoActivo === 'navidad') restaurarModoNormal();
                }, duracionMs);
            }
        }

        function activarModoFiesta() {
            cancelarTimerModo();
            limpiarEfectosVisuales();
            modoActivo = 'fiesta';
            efectosFiesta.style.display = 'block';
            reproducirMedia('fiesta');
            timerModo = setTimeout(() => {
                if (modoActivo === 'fiesta') restaurarModoNormal();
            }, 600000);
        }

        function activarModoBebe(duracionMs = 60000) {
            cancelarTimerModo();
            limpiarEfectosVisuales();
            modoActivo = 'bebe';
            timerModo = setTimeout(() => {
                if (modoActivo === 'bebe') restaurarModoNormal();
            }, duracionMs);
        }

        function activarModoRoto(duracionMs = 12000) {
            cancelarTimerModo();
            limpiarEfectosVisuales();
            modoActivo = 'glitch';
            efectosRoto.style.display = 'block';
            timerModo = setTimeout(() => {
                if (modoActivo === 'glitch') restaurarModoNormal();
            }, duracionMs);
        }

        function cancelarTimerModo() {
            if (timerModo) {
                clearTimeout(timerModo);
                timerModo = null;
            }
        }

        function restaurarModoNormal() {
            cancelarTimerModo();
            modoActivo = null;
            limpiarEfectosVisuales();
            detenerMedia();
            avatar.classList.remove('mini');
            document.body.classList.remove('con-media');
            if (despierto && !enExhibicion) {
                jugarExpresion('idle');
                programarDormirPorInactividad();
            }
        }

        // ==========================================
        // MEDIA: AUDIO REAL + VIDEO YOUTUBE
        // ==========================================
        function desbloquearAudio() {
            try {
                const ctx = new (window.AudioContext || window.webkitAudioContext)();
                if (ctx.state === 'suspended') ctx.resume().catch(() => {});
            } catch (e) {}
        }

        function intentarReproducirAudio() {
            if (!audioPlayer.src) return;
            const p = audioPlayer.play();
            if (p && typeof p.then === 'function') {
                p.then(() => {
                    panelMedia.classList.add('reproduciendo');
                    btnPlayAudio.style.display = 'none';
                    mediaInfo.innerText = 'Sonando música... Titi sigue en la esquina.';
                }).catch(() => {
                    panelMedia.classList.remove('reproduciendo');
                    btnPlayAudio.style.display = 'inline-block';
                    mediaInfo.innerText = 'Pulsa «▶ Reproducir música» para activar el audio.';
                });
            }
        }

        function reproducirMedia(tipo = 'fiesta', queryCustom = null, tituloCustom = null) {
            if (tipo === 'video') {
                reproducirVideo(queryCustom || 'video divertido', tituloCustom || '📺 Video');
                return;
            }

            mediaActiva = true;
            tipoMediaActual = tipo;
            document.body.classList.add('con-media');
            panelMedia.classList.add('activo');
            panelMedia.classList.remove('modo-video');
            panelMedia.classList.add('modo-audio');
            avatar.classList.add('mini');
            avatar.classList.add('despierto');

            ytFrame.src = '';

            let titulo = '';
            if (tipo === 'navidad') titulo = tituloCustom || '🎄 Villancicos navideños';
            else if (tipo === 'fiesta') titulo = tituloCustom || '🎉 Modo fiesta';
            else titulo = tituloCustom || '🎵 Música';

            mediaTitulo.innerText = titulo;
            mediaInfo.innerText = 'Cargando música...';

            const streamUrl = STREAMS[tipo] || STREAMS.fiesta;
            audioPlayer.src = streamUrl;

            panelMedia.classList.remove('reproduciendo');
            btnPlayAudio.style.display = 'inline-block';

            // Intentamos autoarrancar; si Chrome lo bloquea, queda el botón visible
            intentarReproducirAudio();
        }

        async function reproducirVideo(query, titulo) {
            mediaActiva = true;
            tipoMediaActual = 'video';
            document.body.classList.add('con-media');
            panelMedia.classList.add('activo');
            panelMedia.classList.remove('modo-audio');
            panelMedia.classList.add('modo-video');
            avatar.classList.add('mini');
            avatar.classList.add('despierto');

            detenerAudioSolo();

            mediaTitulo.innerText = titulo || '📺 Video';
            mediaInfo.innerText = 'Buscando video en YouTube...';
            ytFrame.src = '';

            try {
                const resp = await fetch(URL_YOUTUBE + encodeURIComponent(query));
                const data = await resp.json();

                if (data && data.video_id) {
                    mediaInfo.innerText = 'Si no inicia solo, toca ▶ sobre el video.';
                    ytFrame.src = `https://www.youtube.com/embed/${data.video_id}?autoplay=1&playsinline=1&rel=0&modestbranding=1`;
                } else {
                    mediaInfo.innerText = 'No encontré un video reproducible. Prueba con otra frase.';
                }
            } catch (e) {
                mediaInfo.innerText = 'No pude conectar con YouTube.';
            }
        }

        function detenerAudioSolo() {
            try {
                audioPlayer.pause();
                audioPlayer.currentTime = 0;
            } catch (e) {}
            panelMedia.classList.remove('reproduciendo');
        }

        function detenerMedia() {
            mediaActiva = false;
            detenerAudioSolo();
            audioPlayer.src = '';
            ytFrame.src = '';
            btnPlayAudio.style.display = 'none';
            panelMedia.classList.remove('activo');
            panelMedia.classList.remove('reproduciendo');
            panelMedia.classList.remove('modo-audio');
            panelMedia.classList.remove('modo-video');
            avatar.classList.remove('mini');
            document.body.classList.remove('con-media');
        }

        function aplicarEmocion(emocion) {
            const clave = (emocion || 'normal').toLowerCase();
            const expresion = MAPA_EMOCIONES[clave] || 'idle';
            jugarExpresion(expresion);

            if (clave === 'navidad') {
                activarModoNavidad(60000, false);
            } else if (clave === 'fiesta') {
                activarModoFiesta();
            } else if (clave === 'bebe') {
                activarModoBebe(60000);
            } else if (clave === 'glitch') {
                activarModoRoto(12000);
            } else if (clave === 'vomito') {
                limpiarEfectosVisuales();
                arcoiris.style.display = 'block';
                setTimeout(() => { arcoiris.style.height = '160px'; }, 80);
                setTimeout(() => {
                    arcoiris.style.height = '0px';
                    setTimeout(() => { arcoiris.style.display = 'none'; }, 400);
                }, 2400);
            }
        }

        // ==========================================
        // HABLAR (sin interrupción por voz)
        // ==========================================
        function detenerHabla() {
            const sintesis = window.speechSynthesis;
            if (sintesis) sintesis.cancel();
            hablando = false;
            estadoExtra.innerText = '';
            if (despierto && !enExhibicion) {
                jugarExpresion('normal');
                programarDormirPorInactividad();
            }
        }

        function hablar(texto, emocionMantenida = null) {
            hablando = true;
            cancelarTemporizadoresDormir();
            detenerMicrofono();

            const sintesis = window.speechSynthesis;
            sintesis.cancel();

            const utterance = new SpeechSynthesisUtterance(texto);
            const voces = sintesis.getVoices();
            const voz = voces.find(v => v.lang.includes('es') && (v.name.includes('Pablo') || v.name.includes('Raul') || v.name.includes('Jorge') || v.name.includes('Male')));
            if (voz) utterance.voice = voz;

            utterance.lang = 'es-ES';
            utterance.pitch = 1.45;
            utterance.rate = 1.0;

            if (emocionMantenida) aplicarEmocion(emocionMantenida);

            utterance.onend = () => {
                hablando = false;
                if (enExhibicion) return;

                if (despierto && !mediaActiva) {
                    setTimeout(() => {
                        if (despierto && !hablando && !enExhibicion) iniciarMicrofono();
                    }, 500);
                }

                programarDormirPorInactividad();
            };

            sintesis.speak(utterance);
        }

        // ==========================================
        // MICRÓFONO Y COMANDOS
        // ==========================================
        function detenerMicrofono() {
            if (reconocimiento) {
                try { reconocimiento.stop(); } catch(e) {}
            }
            escuchando = false;
        }

        function cancelarTemporizadoresDormir() {
            clearTimeout(timerCabezada);
            clearTimeout(timerDormir);
        }

        function programarDormirPorInactividad() {
            cancelarTemporizadoresDormir();
            if (!despierto || hablando || enExhibicion || mediaActiva || modoActivo) return;

            timerCabezada = setTimeout(() => {
                if (despierto && !hablando && !enExhibicion && !mediaActiva && !modoActivo) {
                    jugarExpresion('doze');
                }
            }, TIEMPO_CABEZADA_MS);

            timerDormir = setTimeout(() => {
                if (despierto && !hablando && !enExhibicion && !mediaActiva && !modoActivo) {
                    detenerMicrofono();
                    dormir();
                }
            }, TIEMPO_DORMIR_MS);
        }

        function despertar() {
            despierto = true;
            cancelarTemporizadoresDormir();
            avatar.classList.add('despierto');
            textoAyuda.style.display = 'none';
            estadoExtra.innerText = '';
            jugarExpresion('wake');

            setTimeout(() => {
                if (!enExhibicion) {
                    if (!modoActivo && !mediaActiva) aplicarEmocion('normal');
                    programarDormirPorInactividad();
                }
            }, 600);
        }

        function dormir() {
            if (enExhibicion || mediaActiva || modoActivo) return;
            despierto = false;
            detenerMicrofono();
            cancelarTemporizadoresDormir();
            avatar.classList.remove('despierto');
            textoAyuda.style.display = 'block';
            estadoExtra.innerText = '';
            aplicarEmocion('dormido');
            actualizarRelojSiesta();
        }

        function iniciarExhibicion() {
            if (enExhibicion) return;
            enExhibicion = true;
            detenerMicrofono();
            cancelarTemporizadoresDormir();
            avatar.classList.add('despierto');
            textoAyuda.style.display = 'none';
            estadoExtra.innerText = "🎬 MODO EXHIBICIÓN: mostrando todas las animaciones...";

            let i = 0;
            const intervalo = setInterval(() => {
                if (i >= CATALOGO_ANIMACIONES.length) {
                    clearInterval(intervalo);
                    enExhibicion = false;
                    estadoExtra.innerText = "✅ Exhibición terminada. Toca la pantalla para hablar.";
                    aplicarEmocion('normal');
                    programarDormirPorInactividad();
                    return;
                }
                const item = CATALOGO_ANIMACIONES[i];
                estadoExtra.innerText = `Animación ${i + 1}/${CATALOGO_ANIMACIONES.length}: ${item.nombre} (${item.frase})`;
                jugarExpresion(item.nombre);
                i++;
            }, 1800);
        }

        function probarAnimacionPorFrase(textoUsuario) {
            const t = textoUsuario.toLowerCase();
            if (t.includes('modo exhibición') || t.includes('modo exhibicion') ||
                t.includes('muestra tus animaciones') || t.includes('muéstrame tus animaciones') ||
                t.includes('todas las animaciones') || t.includes('showroom')) {
                iniciarExhibicion();
                return true;
            }
            if (t.includes('prueba ') || t.includes('muestra ') || t.includes('muéstrame ')) {
                for (const item of CATALOGO_ANIMACIONES) {
                    if (t.includes(item.frase) || t.includes(item.nombre)) {
                        estadoExtra.innerText = `Animación de prueba: ${item.nombre} (${item.frase})`;
                        jugarExpresion(item.nombre);
                        return true;
                    }
                }
            }
            return false;
        }

        function iniciarMicrofono() {
            if (enExhibicion || hablando) return;

            const Reconocimiento = window.SpeechRecognition || window.webkitSpeechRecognition;
            if (!Reconocimiento) {
                hablar("Tu navegador no soporta el micrófono.");
                return;
            }

            detenerMicrofono();

            reconocimiento = new Reconocimiento();
            reconocimiento.lang = 'es-ES';
            reconocimiento.continuous = false;

            reconocimiento.onstart = () => {
                escuchando = true;
                if (!mediaActiva) jugarExpresion('observe');
            };

            reconocimiento.onresult = async (event) => {
                escuchando = false;
                const texto = event.results[0][0].transcript;
                const t = texto.toLowerCase().trim();
                estadoExtra.innerText = "Tú: " + texto;
                cancelarTemporizadoresDormir();

                if (/(cállate|callate|silencio|para de hablar|detente|basta titi|para titi)/.test(t)) {
                    detenerHabla();
                    return;
                }

                if (/(modo normal|quita el modo|quitar modo|detén la música|deten la música|para la música|apaga la música|cierra la música)/.test(t)) {
                    restaurarModoNormal();
                    hablar("Listo, modo normal.");
                    return;
                }

                if (t.includes('modo fiesta') || t.includes('pon música') || t.includes('ponerme música') || t.includes('pon algo de música') || t.includes('reproduce música')) {
                    activarModoFiesta();
                    hablar("¡Modo fiesta activado! A bailar conmigo.");
                    return;
                }

                if (t.includes('villancico') || t.includes('música navideña') || t.includes('musica navideña') || t.includes('canta navidad')) {
                    activarModoNavidad(60000, true);
                    jugarExpresion('success');
                    hablar("¡Feliz Navidad! Aquí van los villancicos.");
                    return;
                }

                if (t.includes('pon video') || t.includes('reproduce video') || t.includes('pon el video') || t.includes('youtube')) {
                    const limpio = texto.replace(/titi/ig, '').replace(/pon(me)?( el)? video( de)?/ig, '').replace(/reproduce( el)? video( de)?/ig, '').replace(/youtube/ig, '').trim();
                    reproducirVideo(limpio || 'video divertido', '📺 Video: ' + (limpio || 'video divertido'));
                    hablar("Listo, buscando el video.");
                    return;
                }

                if (probarAnimacionPorFrase(texto)) {
                    programarDormirPorInactividad();
                    return;
                }

                aplicarEmocion('pensando');

                try {
                    const respuesta = await fetch(URL_CEREBRO, {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ texto: texto })
                    });
                    const datos = await respuesta.json();

                    if (datos.detener) {
                        detenerHabla();
                        return;
                    }

                    const emocionRecibida = datos.emocion || 'normal';
                    aplicarEmocion(emocionRecibida);

                    if (datos.respuesta) {
                        hablar(datos.respuesta, emocionRecibida);
                    } else {
                        hablando = false;
                        programarDormirPorInactividad();
                    }
                } catch (error) {
                    aplicarEmocion('triste');
                    hablar("No puedo conectar con mi cerebro en la nube.", 'triste');
                }
            };

            reconocimiento.onerror = (event) => {
                escuchando = false;
                if (event.error === 'no-speech' || event.error === 'aborted') {
                    programarDormirPorInactividad();
                    return;
                }
                if (event.error === 'not-allowed') {
                    hablar("Necesito permiso para el micrófono. Toca la pantalla y permite el micrófono.", 'triste');
                    return;
                }
                aplicarEmocion('confundido');
                hablar("No te escuché bien. Toca la pantalla de nuevo.", 'confundido');
            };

            try {
                reconocimiento.start();
            } catch (e) {
                escuchando = false;
                programarDormirPorInactividad();
            }
        }

        // ==========================================
        // EVENTOS
        // ==========================================
        boton.addEventListener('click', () => {
            desbloquearAudio();

            if (enExhibicion) return;

            if (hablando) {
                detenerHabla();
                return;
            }

            if (!despierto) {
                despertar();
                setTimeout(() => {
                    if (despierto && !hablando) iniciarMicrofono();
                }, 650);
            } else {
                iniciarMicrofono();
            }
        });

        btnSilencio.addEventListener('click', (e) => {
            e.stopPropagation();
            desbloquearAudio();
            detenerHabla();
        });

        btnPlayAudio.addEventListener('click', (e) => {
            e.stopPropagation();
            e.preventDefault();
            desbloquearAudio();
            intentarReproducirAudio();
        });

        panelMedia.addEventListener('click', (e) => {
            if (e.target === panelMedia || e.target.id === 'visualizador' || e.target.classList.contains('barra')) {
                desbloquearAudio();
                if (panelMedia.classList.contains('modo-audio') && !panelMedia.classList.contains('reproduciendo')) {
                    intentarReproducirAudio();
                }
            }
        });

        btnCerrarMedia.addEventListener('click', (e) => {
            e.stopPropagation();
            desbloquearAudio();
            restaurarModoNormal();
        });

        aplicarEmocion('dormido');
    </script>
</body>
</html>
