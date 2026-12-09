// lanzador — las versiones soportadas (versiones.json, lo genera app/tools/versiones.py) y el reconocimiento de un CD
// o de una carpeta instalada del usuario por las firmas (nombre, tamaño y SHA-256 de unos ficheros).
#pragma once
#include <cstdint>
#include <string>
#include <vector>

struct Firma { std::string rel, sha256; uint64_t tam = 0; };

struct Disco {
    std::string rol;       // "cd", "cd2"
    std::string nombre;    // "CD de PC Fútbol 7"
    std::vector<Firma> firmas;
    std::vector<std::vector<std::string>> instalar;   // [["nfc","INST_100.NFC"], ["arbol","FILES",""], …]
    bool copiar_todo = true;
    std::vector<std::string> copiar;                 // si no es todo: entradas de la raíz que van a D:
    std::vector<std::pair<std::string, std::string>> sistema;   // (ruta en el CD, NOMBRE.DLL) → C:\WINDOWS\SYSTEM
    bool solo_instalar = false;   // solo hace falta para instalar (el juego no lo lee como D:): lo sustituye la carpeta instalada
    std::string base;      // el juego ocupa una subcarpeta del CD (PC Calcio 6.0 en Calcio6\ del suyo): guiones, orígenes y DLL de sistema salen de ahí; D: sigue siendo la raíz
};

struct Binario { std::string nombre, sha256; uint64_t tam = 0; bool solo_sistema = false; };

// las actualizaciones oficiales que se aplican tras instalar (PC Fútbol 2001): cada paquete (EXE) lleva un .RTP que
// aplica el parcheador traducido; algunos dejan además ficheros que se copian a la instalación
struct Parche { std::string nombre, sha256, rtp; uint64_t tam = 0; std::vector<std::pair<std::string, std::string>> copias; };
struct Parches {
    std::string nombre;                                             // "la carpeta ACTUALIZ con las 13 actualizaciones…"
    std::vector<Parche> ficheros;                                   // en el orden en que se aplican
    std::vector<std::pair<std::string, std::string>> escribe;       // ficheros que quedan al final (update.ini → "V3.6")
    std::string programa = "pcfpatch";                              // el parcheador traducido que las aplica
    // si no está vacío, las actualizaciones vienen sueltas (el .RTP tal cual, no dentro de un paquete) y el parcheador
    // original son estos ficheros de la misma carpeta (Actualización Era Camacho: Patch.exe y patchw32.dll)
    std::vector<std::string> parcheador;
};

// un mod con programa propio (1-nov-2026): su EXE cambia código, no solo datos e inmediatos, así que se juega con su
// propia traducción (core/juegos/<programa>, «mod_de» en su juego.json). Se reconoce por el fichero del mod.
struct ModPrograma {
    std::string programa, nombre, fichero, sha256;
    uint64_t tam = 0;
};

struct Version {
    std::string id, nombre, detalle, carpeta, nota, extra;
    std::string corto;   // para la portada de la tarjeta si no hay carátula: «7 PLUS», «5.0 ORO»
    std::vector<std::string> omitir;   // destinos (en minúsculas) que los guiones del instalador dejarían y no se instalan
    std::string sigla = "PCF";   // lo que va encima de `corto` en esa portada: «PCF», «PCB» (PC Basket), «SEL» (Selección Española)
    std::string portada, etiqueta;   // carátula (assets/portadas/<portada>) y la edición que se escribe encima («Plus»)
    int anio = 0;
    std::vector<std::pair<std::string, std::string>> extra_copias;   // copias de ficheros extra con otro nombre
    std::vector<std::string> programas;
    bool dos = false, necesita_cd = true, solo_instalada = false;
    std::vector<Disco> discos;
    // operaciones para después de instalar (Runaway): «bytes fichero desplazamiento hex» cambia bytes de un fichero de la
    // instalación; «windows fichero texto» escribe un fichero en C:\WINDOWS; «enlace_cd origen destino» deja en la
    // carpeta del CD (<id>/iso) un fichero de la instalación sin duplicarlo (enlace duro; si no se puede, copia)
    std::vector<std::vector<std::string>> despues;
    std::vector<Binario> binarios;
    std::vector<Firma> instalada;   // firmas de una carpeta C:\<carpeta> ya instalada
    Parches parches;                // si no está vacío, hace falta además la carpeta de las actualizaciones (rol "parches")
    std::vector<ModPrograma> mods_programa;   // mods que se juegan con su propio programa traducido

    std::string titulo() const { return nombre + (detalle.empty() ? "" : " · " + detalle); }
    const Disco *disco(const std::string &rol) const { for (auto &d : discos) if (d.rol == rol) return &d; return nullptr; }
    // qué fuentes hacen falta: los discos (por rol), si solo_instalada "instalada", y "parches" si hay actualizaciones.
    // con_instalada: el usuario ha dado la carpeta instalada, que sustituye a los discos que solo sirven para instalar
    std::vector<std::string> roles_necesarios(bool con_instalada = false) const;
    bool admite_instalada() const { if (solo_instalada) return true; for (auto &d : discos) if (d.solo_instalar) return true; return false; }
    std::string nombre_rol(const std::string &rol) const;
};

struct Coincidencia { const Version *v; std::string rol; std::string carpeta; };   // carpeta: donde está de verdad

struct Versiones {
    std::vector<Version> lista;
    std::string generado;
    bool cargar(const std::string &path, std::string &error);
    // qué es la carpeta `dir` (un CD, una instalación); también mira un nivel de subcarpetas
    std::vector<Coincidencia> identificar(const std::string &dir) const;
    const Version *por_id(const std::string &id) const { for (auto &v : lista) if (v.id == id) return &v; return nullptr; }
};

bool firma_coincide(const std::string &dir, const Firma &f);
// la ruta de un paquete de actualización dentro de `dir`: por su nombre o, si no está, por tamaño y SHA-256 (los
// paquetes circulan renombrados, «01 - PCFACT01.exe»); "" si no está
std::string localizar_parche(const std::string &dir, const Parche &pa);
