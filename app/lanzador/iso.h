// iso.h — lectura propia de una imagen de CD (ISO 9660, con Joliet si lo trae), para cuando el sistema no la monta:
// Windows se niega con las ISO «dispersas» (así las dejan algunos gestores de descargas), comprimidas o cifradas por
// NTFS, o en discos que no son NTFS; y ningún sistema monta las imágenes «crudas» de 2352 bytes por sector (.bin/.mdf
// renombradas). Se saca el contenido a una carpeta, que la app usa después como la carpeta del CD.
#pragma once
#include <cstdint>
#include <string>

#include "util.h"

namespace iso {
// ¿es una imagen de CD que sabemos leer? (mira el descriptor de volumen)
bool reconoce(const std::string &imagen);
// saca todo el contenido a `destino` (se crea). `pr` (opcional): hecho/total en bytes y cancelación. false si la
// imagen no se reconoce, está truncada o falla la escritura; `error` dice por qué.
bool extraer(const std::string &imagen, const std::string &destino, std::string &error, util::Progreso *pr = nullptr);
}   // namespace iso
