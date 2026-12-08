// programas.h — los programas traducidos de los juegos, que ya no van dentro del paquete de la app (con todos pasaba
// de los 2 GB que admite un fichero de una release de GitHub): cada juego tiene su paquete (un .zip con sus programas)
// en una release de github.com/nuvolacat/pcfsite-source, y la app lo baja la primera vez que hace falta.
//
// programas.json (en los recursos de la app, lo escribe app/tools/paquetes.py al empaquetar) dice, para esta plataforma,
// qué paquetes hay: fichero, release (tag) donde está, tamaño y SHA-256, y sus ficheros con tamaño y SHA-256. Un paquete
// se baja a <base>/programas, se comprueba y se desempaqueta allí. Si los ficheros ya están junto a la app con ese mismo
// SHA-256 (una instalación de Windows actualizada desde una versión que los llevaba dentro) se usan esos, sin bajar nada.
// Sin programas.json (desarrollo) todo se busca junto al lanzador, como siempre.
#pragma once
#include <cstdint>
#include <string>
#include <vector>

#include "util.h"

namespace programas {

// al arrancar: carga programas.json y prepara la carpeta de los programas bajados
void preparar();
// el paquete de un programa («pcf7-dbasewin» → «pcf7»)
std::string paquete_de(const std::string &programa);
// ¿están sus programas (bajados o junto a la app)?
bool listo(const std::string &paquete);
// lo que mide su descarga (0 si no hay que bajar nada o no se conoce)
uint64_t tam_descarga(const std::string &paquete);
// el fichero que crece mientras se baja (para la barra de progreso)
std::string parcial(const std::string &paquete);
// lo baja si hace falta (bloquea); `pr` (opcional): hecho/total en bytes. false con `error`
bool asegurar(const std::string &paquete, std::string &error, util::Progreso *pr = nullptr);
// el fichero del programa (ejecutable, o DLL en Windows) que hay que usar; "" si no está
std::string ruta(const std::string &programa);
// la orden que arranca un programa: en macOS y Linux su ejecutable; en Windows, este mismo con «--programa <nombre>»
std::vector<std::string> orden(const std::string &programa);

}   // namespace programas
