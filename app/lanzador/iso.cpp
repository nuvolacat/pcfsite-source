// iso.cpp — ver iso.h. ISO 9660 (ECMA-119) nivel 1-3 y Joliet (nombres largos en UCS-2); sin Rock Ridge ni UDF, que
// los CD de estos juegos no usan. Sectores de 2048 bytes, o crudos de 2352 (modo 1: datos en +16; modo 2 forma 1: +24).
#include "iso.h"

#include <cstring>
#include <fstream>
#include <set>
#include <vector>

namespace iso {
namespace {

struct Imagen {
    std::ifstream f;
    uint64_t tam = 0;
    uint32_t sector = 2048, cabecera = 0;   // bytes por sector en el fichero y dónde empiezan sus 2048 de datos
    uint64_t sectores() const { return tam / sector; }
    bool lee_sector(uint32_t lba, char *dst) {
        if (lba >= sectores()) return false;
        f.clear();
        f.seekg((std::streamoff)((uint64_t)lba * sector + cabecera));
        f.read(dst, 2048);
        return f.gcount() == 2048;
    }
    bool abre(const std::string &ruta) {
        tam = util::tam(ruta);
        f.open(ruta, std::ios::binary);
        if (!f) return false;
        static const uint32_t formas[][2] = {{2048, 0}, {2352, 16}, {2352, 24}, {2336, 8}, {2336, 0}};
        char b[2048];
        for (auto &fo : formas) {
            sector = fo[0]; cabecera = fo[1];
            if (lee_sector(16, b) && memcmp(b + 1, "CD001", 5) == 0) return true;
        }
        return false;
    }
};

uint32_t le32(const unsigned char *p) { return p[0] | p[1] << 8 | p[2] << 16 | (uint32_t)p[3] << 24; }

struct Entrada { std::string nombre; uint32_t lba; uint64_t tam; bool dir; };

std::string utf8_de_ucs2be(const unsigned char *p, size_t n) {
    std::string o;
    for (size_t i = 0; i + 1 < n; i += 2) {
        uint32_t c = p[i] << 8 | p[i + 1];
        if (c < 0x80) o += (char)c;
        else if (c < 0x800) { o += (char)(0xC0 | c >> 6); o += (char)(0x80 | (c & 0x3F)); }
        else { o += (char)(0xE0 | c >> 12); o += (char)(0x80 | ((c >> 6) & 0x3F)); o += (char)(0x80 | (c & 0x3F)); }
    }
    return o;
}

// el nombre tal como lo enseña el sistema al montar el CD: sin «;1» ni el punto final de los que no tienen extensión
std::string limpia(std::string n) {
    size_t pc = n.rfind(';');
    if (pc != std::string::npos) n.erase(pc);
    if (!n.empty() && n.back() == '.') n.pop_back();
    for (char &c : n) if (c == '/' || c == '\\' || c == ':') c = '_';
    return n;
}

// las entradas de un directorio (sin «.» ni «..»); los ficheros en varios trozos (más de 4 GB) no se admiten
bool lista(Imagen &im, uint32_t lba, uint32_t tam, bool joliet, std::vector<Entrada> &out) {
    if (tam > (64u << 20)) return false;
    std::vector<char> d((tam + 2047) / 2048 * 2048);
    for (uint32_t s = 0; s * 2048 < d.size(); s++) if (!im.lee_sector(lba + s, d.data() + s * 2048)) return false;
    size_t o = 0;
    while (o < tam) {
        const unsigned char *r = (const unsigned char *)d.data() + o;
        unsigned len = r[0];
        if (len == 0) { o = (o / 2048 + 1) * 2048; continue; }   // el resto del sector va vacío
        if (len < 34 || o + len > d.size()) return false;
        unsigned nl = r[32];
        if (33 + nl > len) return false;
        if (!(nl == 1 && (r[33] == 0 || r[33] == 1))) {
            Entrada e;
            e.lba = le32(r + 2) + r[1];   // (+ los sectores de atributos extendidos)
            e.tam = le32(r + 10);
            e.dir = r[25] & 2;
            if (r[25] & 0x80) return false;
            e.nombre = limpia(joliet ? utf8_de_ucs2be(r + 33, nl) : util::cp1252_a_utf8(std::string((const char *)r + 33, nl)));
            if (!e.nombre.empty() && e.nombre != "." && e.nombre != "..") out.push_back(e);
        }
        o += len;
    }
    return true;
}

struct Raiz { uint32_t lba = 0, tam = 0; bool joliet = false; };

bool raiz_de(Imagen &im, Raiz &rz) {
    char b[2048];
    bool hay = false;
    for (uint32_t s = 16; s < 64 && im.lee_sector(s, b); s++) {
        const unsigned char *u = (const unsigned char *)b;
        if (memcmp(b + 1, "CD001", 5) != 0 || u[0] == 255) break;
        bool jol = u[0] == 2 && u[88] == 0x25 && u[89] == 0x2F && (u[90] == 0x40 || u[90] == 0x43 || u[90] == 0x45);
        if (u[0] == 1 && !hay) { rz.lba = le32(u + 156 + 2); rz.tam = le32(u + 156 + 10); rz.joliet = false; hay = true; }
        if (jol) { rz.lba = le32(u + 156 + 2); rz.tam = le32(u + 156 + 10); rz.joliet = true; hay = true; break; }
    }
    return hay;
}

struct Fichero { std::string ruta; uint32_t lba; uint64_t tam; };

bool recorre(Imagen &im, const Raiz &rz, uint32_t lba, uint32_t tam, const std::string &rel, int nivel, std::set<uint32_t> &vistos,
             std::vector<std::string> &dirs, std::vector<Fichero> &fs) {
    if (nivel > 32 || !vistos.insert(lba).second) return false;
    std::vector<Entrada> es;
    if (!lista(im, lba, tam, rz.joliet, es)) return false;
    for (const Entrada &e : es) {
        std::string r = rel.empty() ? e.nombre : rel + "/" + e.nombre;
        if (e.dir) {
            dirs.push_back(r);
            if (!recorre(im, rz, e.lba, (uint32_t)e.tam, r, nivel + 1, vistos, dirs, fs)) return false;
        } else {
            if (e.tam && (uint64_t)e.lba + (e.tam + 2047) / 2048 > im.sectores()) return false;   // imagen truncada
            fs.push_back({r, e.lba, e.tam});
        }
    }
    return true;
}

}   // namespace

bool reconoce(const std::string &imagen) {
    Imagen im;
    Raiz rz;
    return im.abre(imagen) && raiz_de(im, rz);
}

bool extraer(const std::string &imagen, const std::string &destino, std::string &error, util::Progreso *pr) {
    Imagen im;
    Raiz rz;
    if (!im.abre(imagen) || !raiz_de(im, rz)) { error = "no es una imagen de CD (ISO 9660)"; return false; }
    std::vector<std::string> dirs;
    std::vector<Fichero> fs;
    std::set<uint32_t> vistos;
    if (!recorre(im, rz, rz.lba, rz.tam, "", 0, vistos, dirs, fs) || fs.empty()) { error = "la imagen está incompleta o dañada"; return false; }
    uint64_t total = 0;
    for (const Fichero &f : fs) total += f.tam;
    if (util::espacio_libre(util::carpeta_de(destino)) < total + (64u << 20)) { error = "no hay sitio en el disco (" + util::humano(total) + ")"; return false; }
    if (pr) { pr->total = total; pr->hecho = 0; }
    if (!util::mkdirs(destino)) { error = "no se puede crear " + destino; return false; }
    for (const std::string &d : dirs) util::mkdirs(destino + "/" + d);
    std::vector<char> buf(2048 * 256);
    for (const Fichero &f : fs) {
        std::ofstream out(destino + "/" + f.ruta, std::ios::binary | std::ios::trunc);
        if (!out) { error = "no se puede escribir " + f.ruta; return false; }
        uint64_t falta = f.tam;
        uint32_t lba = f.lba;
        while (falta) {
            if (pr && pr->cancelar) { error = "cancelado"; return false; }
            uint64_t n = 0;
            if (im.sector == 2048) {   // seguidos: de una vez
                n = falta < buf.size() ? falta : buf.size();
                im.f.clear();
                im.f.seekg((std::streamoff)((uint64_t)lba * 2048));
                im.f.read(buf.data(), (std::streamsize)n);
                if ((uint64_t)im.f.gcount() != n) { error = "la imagen está incompleta"; return false; }
                lba += (uint32_t)((n + 2047) / 2048);
            } else {
                while (n + 2048 <= buf.size() && n < falta) {
                    if (!im.lee_sector(lba++, buf.data() + n)) { error = "la imagen está incompleta"; return false; }
                    n += 2048;
                }
                if (n > falta) n = falta;
            }
            out.write(buf.data(), (std::streamsize)n);
            if (!out) { error = "no se puede escribir " + f.ruta + " (¿disco lleno?)"; return false; }
            falta -= n;
            if (pr) pr->hecho += n;
        }
    }
    return true;
}

}   // namespace iso
