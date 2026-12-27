#!/bin/bash
# Publica source.pcfsite.com (dist/, generada por build.py); con --nginx, también su configuración de nginx.
# Accesos en deploy.env (no versionado): DEPLOY_HOST=root@servidor Doku y DEPLOY_KEY (clave SSH de root), desde el 05-nov-2026.
set -euo pipefail
cd "$(dirname "$0")"
source deploy.env
: "${DEPLOY_HOST:?}" "${DEPLOY_KEY:?falta DEPLOY_KEY en deploy.env (clave SSH de root del servidor Doku)}"
SSHOPTS="${DEPLOY_SSH_OPTS:-} -i $DEPLOY_KEY -o IdentitiesOnly=yes -o BatchMode=yes"
# --nginx: también la configuración de nginx; --jugar: también los juegos en el navegador (desde core/, compilado
# con emcmake; los datos van aparte a R2 con tools/subir_r2.py)
NG=0; JUGAR=0
# id | carpeta de la compilación web en core/ | título de la página | programa principal si no es «manager» (PCF4: el menú PCFUTBOL)
JUEGOS_WEB=("pcf7|build/web|PC Fútbol 7" "pcf7plus|build/web-pcf7plus|PC Fútbol 7 Plus" "pcf6|build/web-pcf6|PC Fútbol 6.0"
            "pcf6oro|build/web-pcf6oro|PC Fútbol 6.0 Edición de Oro" "pcf5|build/web-pcf5|PC Fútbol 5.0" "pcf5oro|build/web-pcf5oro|PC Fútbol 5.0 Edición de Oro"
            "pcf5arg|build/web-pcf5arg|PC Fútbol 5.0 Apertura 97|managarg" "pcf6arg|build/web-pcf6arg|PC Fútbol 6.0 Apertura 98|managarg"
            "pcf4|build/web-pcf4|PC Fútbol 4.0|pcfutbol"
            "pcf2000|build/web-pcf2000|PC Fútbol 2000|manager"
            "pcf2001|build/web-pcf2001|PC Fútbol 2001|manager"
            "pcf2001act|build/web-pcf2001act|PC Fútbol 2001 · Actualización 26/27|manager"
            "pcf2001fran|build/web-pcf2001fran|PC Fútbol 2001 Remastered 26/27|manager"
            "pcf2000base|build/web-pcf2000base|PC Fútbol 2000 (base)|manager"
            "pcbasket45|build/web-pcbasket45|PC Basket 4.5|basket4"
            "pcbasket6|build/web-pcbasket6|PC Basket 6.0|manager"
            "pcbasket65|build/web-pcbasket65|PC Basket 6.5|manager"
            "pcsel96|build/web-pcsel96|PC Selección Española · Eurocopa '96|dbase"
            "pcsel98|build/web-pcsel98|PC Fútbol Selección Española · Mundial '98|managsel"
            "pcsel98act|build/web-pcsel98act|PC Fútbol Selección Española · Mundial '98 · Era Camacho|managsel"
            "pcsel2000|build/web-pcsel2000|PC Fútbol Selección Española · Europa 2000|manager"
            "pcbarca|build/web-pcbarca|PC Barça|manager"
            "pcbarcacat|build/web-pcbarcacat|PC Barça · Català|managcat"
            "pcbarca99|build/web-pcbarca99|PC Barça '99|manager"
            "pcbarca99cat|build/web-pcbarca99cat|PC Barça '99 · Català|managcat"
            "pcbarcabasket99|build/web-pcbarcabasket99|PC Barça Basket '99|managesp"
            "pcbarcabasket99cat|build/web-pcbarcabasket99cat|PC Barça Basket '99 · Català|managcat"
            "pcrm|build/web-pcrm|PC Real Madrid '99|manager"
            "pcrmbasket99|build/web-pcrmbasket99|PC Real Madrid Basket '99|manager"
            "pcrm2000|build/web-pcrm2000|PC Real Madrid 2000|manager" "pcatm2000|build/web-pcatm2000|PC Atlético de Madrid 2000|manager"
            "pccalcio4|build/web-pccalcio4|PC Calcio 4.0|pcfutbol" "pccalcio5|build/web-pccalcio5|PC Calcio 5.0|manager"
            "pccalcio6|build/web-pccalcio6|PC Calcio 6.0|manager" "pcarg5|build/web-pcarg5|PC Argentina 5.0|manager"
            "pcpremier5|build/web-pcpremier5|PC Premier 5.0|manager" "pcpremier6|build/web-pcpremier6|PC Premier 6.0|managpre" "pcfrance|build/web-pcfrance|PC France 5.0|manager" "pcriver|build/web-pcriver|PC River|managriver"
            "pcf4arg|build/web-pcf4arg|PC Fútbol 4.0 Apertura 96|futbol4a" "pccalcio4it|build/web-pccalcio4it|PC Calcio 4.0 (Italia)|pcfutbol"
            "pccalcio5it|build/web-pccalcio5it|PC Calcio 5.0 (Italia)|manager" "pccalcio6it|build/web-pccalcio6it|PC Calcio 6.0 (Italia)|managcal"
            "pccalcio6plusit|build/web-pccalcio6plusit|PC Calcio 6.0 Plus (Italia)|managcal"
            "pccalcio7it|build/web-pccalcio7it|PC Calcio 7 (Italia)|managcal" "pccalcio7plusit|build/web-pccalcio7plusit|PC Calcio 7 Plus (Italia)|managcal"
            "pccalcio2000it|build/web-pccalcio2000it|PC Calcio 2000 (Italia)|managcal" "pccalcio2000plusit|build/web-pccalcio2000plusit|PC Calcio 2000 Plus (Italia)|managcal"
            "pccalcio2000eurit|build/web-pccalcio2000eurit|PC Calcio 2000 Europei (Italia)|manager" "pccalcio2001it|build/web-pccalcio2001it|PC Calcio 2001 (Italia)|managcal"
            "elf|build/web-elf|Euro League Football (Inglaterra)|managpre" "elf2000|build/web-elf2000|Euro League Football 2000 (Alemania)|manager"
            "premiermanager97|build/web-premiermanager97|Premier Manager 97|manager" "premiermanager98|build/web-premiermanager98|Premier Manager 98|manager" "premiermanager99|build/web-premiermanager99|Premier Manager 99|managpre"
            "justicieros|build/web-justicieros|Los Justicieros|zorton" "eurotour|build/web-eurotour|EuroTour Cycling|eurotour" "pcatletismo2000|build/web-pcatletismo2000|PC Atletismo 2000|pca" "pcatletismo2000ext|build/web-pcatletismo2000ext|PC Atletismo 2000 Extended Edition|pca2000"
            "runaway|build/web-runaway|Runaway: A Road Adventure|runaway"
            "hollywoodmonsters|build/web-hollywoodmonsters|Hollywood Monsters|monsters"
            "igor|build/web-igor|Igor: Objetivo Uikokahonia|igor")
# --jugar=<id>[,<id>…]: solo esos juegos (los demás se quedan como estén en el servidor)
SOLO=""
for a in "$@"; do case "$a" in --nginx) NG=1 ;; --jugar) JUGAR=1 ;; --jugar=*) JUGAR=1; SOLO=",${a#--jugar=}," ;; *) echo "opción desconocida: $a"; exit 1 ;; esac; done
python3 build.py
for f in dist/topbar.js dist/pcf/*.js; do node --check "$f"; done
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/web" "$T/nginx" "$T/deploy"
rsync -a dist/ "$T/web/"
cp deploy/nginx-*.conf "$T/nginx/"
cp deploy/remote.sh "$T/deploy/"
mkdir -p "$T/servicio"
cp servicio/*.py servicio/copia.sh "$T/servicio/"   # (el servicio y sus temporizadores los gestiona el panel Doku: pcf-source, pcf-source-copia, pcf-source-limpiar)
if [ "$JUGAR" = 1 ]; then
  # cada juego en el navegador: /jugar/<id>/ con su programa (compilado en core/) y los datos en R2 (datos.pcfsite.com/<id>)
  P7=core
  for J in "${JUEGOS_WEB[@]}"; do
    IFS='|' read -r id web titulo principal datos <<< "$J"; principal=${principal:-manager}; datos=${datos:-https://datos.pcfsite.com/$id}
    [ -z "$SOLO" ] || [[ "$SOLO" == *",$id,"* ]] || continue
    mkdir -p "$T/jugar/$id"
    cp "$P7/$web"/juego*.js "$P7/$web"/juego*.wasm "$P7/web/inicio.js" "$P7/web/partidas.js" "$T/jugar/$id/"
    rm -f "$T/jugar/$id/juego-proquini."*   # ProQuinielas está desfasado
    # páginas HTML del juego que pinta el navegador (la «Historia» de los PC Real Madrid / Atlético 2000: core/tools/web_paginas.py)
    if [ -d "$P7/build/$id/web-site/paginas" ]; then cp -R "$P7/build/$id/web-site/paginas" "$T/jugar/$id/"; fi
    # versión de esta compilación: los .js y .wasm se piden con ?v=<versión>, así el navegador nunca mezcla un
    # juego.js guardado de un despliegue anterior con el .wasm nuevo
    ver=$(cat "$T/jugar/$id"/juego*.js "$T/jugar/$id"/juego*.wasm "$T/jugar/$id"/inicio.js "$T/jugar/$id"/partidas.js | shasum | cut -c1-12)
    # «Añadir a pantalla de inicio»: el manifiesto y el icono de este juego, y su nombre corto (tools/iconos_pwa.py)
    app=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["short_name"])' "site/pcf/pwa/$id.webmanifest")
    sed -e "s|<html lang=\"es\" data-juego=\"pcf7\">|<html lang=\"es\" data-juego=\"$id\" data-datos=\"$datos\" data-version=\"$ver\" data-principal=\"$principal\">|" \
        -e "s|<script src=\"partidas.js\">|<script src=\"partidas.js?v=$ver\">|" -e "s|<script src=\"inicio.js\">|<script src=\"inicio.js?v=$ver\">|" \
        -e "s|/pcf/pwa/pcf7|/pcf/pwa/$id|g" -e "s|name=\"apple-mobile-web-app-title\" content=\"PC Fútbol 7\"|name=\"apple-mobile-web-app-title\" content=\"$app\"|" \
        -e "s|<title>PC Fútbol 7</title>|<title>$titulo</title>|" "$P7/web/index.html" > "$T/jugar/$id/index.html"
    grep -q "/pcf/pwa/$id.webmanifest" "$T/jugar/$id/index.html"
    grep -q "apple-mobile-web-app-title\" content=\"$app\"" "$T/jugar/$id/index.html"
    grep -q "data-datos=\"$datos\" data-version=\"$ver\"" "$T/jugar/$id/index.html"
    grep -q "inicio.js?v=$ver" "$T/jugar/$id/index.html"
    grep -q "<title>$titulo</title>" "$T/jugar/$id/index.html"
    gzip -9 -k "$T/jugar/$id"/juego*.wasm "$T/jugar/$id"/juego*.js
  done
fi   # sin --jugar, remote.sh no toca lo que ya haya en el servidor
rsync -rlt --delete --rsync-path="mkdir -p -m 700 source-deploy && chmod 700 source-deploy && rsync" \
  -e "ssh $SSHOPTS" "$T/" "$DEPLOY_HOST:source-deploy/"
ssh $SSHOPTS "$DEPLOY_HOST" "bash \"\$HOME/source-deploy/deploy/remote.sh\" \"\$HOME/source-deploy\" $NG"
