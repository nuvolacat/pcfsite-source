// programas.cpp — ver programas.h
#include "programas.h"

#include "json.h"
#include "zip.h"

#include <SDL3/SDL.h>
#include <sys/stat.h>
#ifndef _WIN32
#include <unistd.h>
#endif

#include <atomic>
#include <map>
#include <mutex>
#include <thread>

namespace programas {
namespace {

struct Fichero { std::string nombre, sha256; uint64_t tam = 0; };
struct Paquete { std::string id, fichero, tag, sha256; uint64_t tam = 0; std::vector<Fichero> ficheros; };

std::vector<Paquete> g_paquetes;
std::string g_url;        // …/releases/download
bool g_hay_lista = false;
std::mutex g_mx;          // (la caché de comprobaciones)

const Paquete *busca(const std::string &id) {
    for (const Paquete &p : g_paquetes) if (p.id == id) return &p;
    return nullptr;
}

std::string raiz() { return util::dir_base() + "/programas"; }
// donde quedan los programas bajados. En macOS y Linux, con la forma de la app (Contents/MacOS, y a su lado enlaces a
// Frameworks y Resources de la app): así cada programa encuentra SDL3 y las fuentes igual que cuando iba dentro
std::string dir_bajados() {
#ifdef _WIN32
    return raiz();
#else
    return raiz() + "/Contents/MacOS";
#endif
}
// donde estaban cuando iban con la app
std::string dir_incluidos() {
#ifdef _WIN32
    return util::dir_ejecutables() + "/programas";
#else
    return util::dir_ejecutables();
#endif
}
std::string nombre_fichero(const std::string &programa) {
#ifdef _WIN32
    return programa + ".dll";
#else
    return programa;
#endif
}

// SHA-256 de un fichero junto a la app, recordado por tamaño y fecha (son de 50 a 200 MB: no se recalcula en cada arranque)
std::string sha_recordado(const std::string &f) {
    struct stat st;
    if (::stat(f.c_str(), &st) != 0) return "";
    std::string clave = f + "\t" + std::to_string((uint64_t)st.st_size) + "\t" + std::to_string((long long)st.st_mtime);
    std::lock_guard<std::mutex> lk(g_mx);
    static std::map<std::string, std::string> cache;
    static bool leida = false;
    std::string fc = raiz() + "/comprobados.txt";
    if (!leida) {
        leida = true;
        std::string t = util::leer(fc);
        size_t i = 0;
        while (i < t.size()) {
            size_t j = t.find('\n', i);
            if (j == std::string::npos) j = t.size();
            std::string l = t.substr(i, j - i);
            i = j + 1;
            size_t s = l.rfind('\t');
            if (s != std::string::npos) cache[l.substr(0, s)] = l.substr(s + 1);
        }
    }
    auto it = cache.find(clave);
    if (it != cache.end()) return it->second;
    std::string h = util::sha256_fichero(f);
    cache[clave] = h;
    std::string t;
    for (auto &kv : cache) if (util::existe(kv.first.substr(0, kv.first.find('\t')))) t += kv.first + "\t" + kv.second + "\n";
    util::mkdirs(raiz());
    util::escribir(fc, t);
    return h;
}

bool bajado(const Paquete &p) {
    if (util::leer(dir_bajados() + "/" + p.id + ".ok") != p.sha256) return false;
    for (const Fichero &f : p.ficheros) if (util::tam(dir_bajados() + "/" + f.nombre) != f.tam || !util::existe(dir_bajados() + "/" + f.nombre)) return false;
    return true;
}
bool incluido(const Paquete &p) {
    for (const Fichero &f : p.ficheros) {
        std::string r = dir_incluidos() + "/" + f.nombre;
        if (!util::existe(r) || util::tam(r) != f.tam) return false;
    }
    for (const Fichero &f : p.ficheros) if (sha_recordado(dir_incluidos() + "/" + f.nombre) != f.sha256) return false;
    return true;
}

std::string curl() {
#ifdef _WIN32
    const char *w = getenv("SystemRoot");   // el curl.exe de Windows (System32), no uno cualquiera del PATH
    return w ? std::string(w) + "\\System32\\curl.exe" : "curl.exe";
#else
    return "curl";
#endif
}

}   // namespace

void preparar() {
    g_paquetes.clear();
    g_hay_lista = false;
    Json j;
    if (!Json::parsea(util::leer(util::dir_recursos() + "/programas.json"), j)) return;
    g_url = j["url"].str();
    if (const char *v = getenv("PCF_PROGRAMAS_URL"); v && *v) g_url = v;   // pruebas: otra dirección (vale file://)
    const Json &ps = j["paquetes"];
    for (size_t i = 0; i < ps.size(); i++) {
        Paquete p;
        p.id = ps[i]["id"].str(); p.fichero = ps[i]["fichero"].str(); p.tag = ps[i]["tag"].str();
        p.sha256 = ps[i]["sha256"].str(); p.tam = (uint64_t)ps[i]["tam"].num();
        const Json &fs = ps[i]["ficheros"];
        for (size_t k = 0; k < fs.size(); k++) { Fichero f; f.nombre = fs[k][0].str(); f.tam = (uint64_t)fs[k][1].num(); f.sha256 = fs[k][2].str(); p.ficheros.push_back(f); }
        if (!p.id.empty() && !p.ficheros.empty()) g_paquetes.push_back(p);
    }
    g_hay_lista = !g_paquetes.empty();
    if (!g_hay_lista) return;
    util::mkdirs(dir_bajados());
#ifndef _WIN32
    // los enlaces a la app (que puede haberse movido o actualizado): se rehacen en cada arranque
    std::string c = raiz() + "/Contents";
    std::string app = util::carpeta_de(util::dir_ejecutables());   // …/Contents (macOS)
    struct { const char *nombre; std::string destino; } enlaces[] = {
        {"Frameworks", app + "/Frameworks"}, {"Resources", util::dir_recursos()}};
    for (auto &e : enlaces) {
        std::string l = c + "/" + e.nombre;
        ::unlink(l.c_str());
        if (util::es_dir(e.destino)) (void)!::symlink(e.destino.c_str(), l.c_str());
    }
    // (fuera de un .app, SDL da como carpeta base la del ejecutable: las fuentes, también ahí)
    std::string lf = dir_bajados() + "/fonts";
    ::unlink(lf.c_str());
    if (util::es_dir(util::dir_recursos() + "/fonts")) (void)!::symlink((util::dir_recursos() + "/fonts").c_str(), lf.c_str());
#endif
}

std::string paquete_de(const std::string &programa) {
    size_t g = programa.find('-');
    return g == std::string::npos ? programa : programa.substr(0, g);
}

bool listo(const std::string &paquete) {
    const Paquete *p = busca(paquete);
    if (!p) return true;   // sin lista, o un programa que no está en ella: lo que haya junto a la app
    return bajado(*p) || incluido(*p);
}

uint64_t tam_descarga(const std::string &paquete) {
    const Paquete *p = busca(paquete);
    return p && !listo(paquete) ? p->tam : 0;
}

std::string parcial(const std::string &paquete) {
    const Paquete *p = busca(paquete);
    return p ? raiz() + "/" + p->fichero + ".parte" : "";
}

bool asegurar(const std::string &paquete, std::string &error, util::Progreso *pr) {
    const Paquete *p = busca(paquete);
    if (!p || listo(paquete)) return true;
    util::mkdirs(dir_bajados());
    std::string parte = parcial(paquete), url = g_url + "/" + p->tag + "/" + p->fichero;
    ::remove(parte.c_str());
    if (util::espacio_libre(raiz()) < p->tam * 5) { error = "no hay sitio en el disco para el programa del juego"; return false; }
    if (pr) { pr->total = p->tam; pr->hecho = 0; }
    std::atomic<bool> fin{false};
    int rc = -1;
    std::string salida;
    std::thread h([&] {
        rc = util::ejecutar({curl(), "-fsSL", "--retry", "3", "--connect-timeout", "20", "-H", "User-Agent: PCFSite-Source", "-o", parte, url}, salida);
        fin = true;
    });
    while (!fin) { SDL_Delay(150); if (pr) pr->hecho = util::tam(parte); }
    h.join();
    if (rc != 0) {
        ::remove(parte.c_str());
        error = rc == -1 ? "no se encuentra curl para bajar el programa del juego"
                         : "no se ha podido bajar el programa del juego (¿sin conexión?). Hace falta internet la primera vez que se usa cada juego.";
        SDL_Log("curl %s: %d %s", url.c_str(), rc, salida.c_str());
        return false;
    }
    if (util::tam(parte) != p->tam || util::sha256_fichero(parte) != p->sha256) {
        ::remove(parte.c_str());
        error = "el programa del juego que se ha bajado no es el esperado (la descarga se ha cortado o el fichero ha cambiado)";
        return false;
    }
    ::remove((dir_bajados() + "/" + p->id + ".ok").c_str());
    for (const Fichero &f : p->ficheros) ::remove((dir_bajados() + "/" + f.nombre).c_str());
    std::string ez;
    if (!zip_extraer(parte, dir_bajados(), ez)) { ::remove(parte.c_str()); error = "no se puede desempaquetar el programa del juego: " + ez; return false; }
    ::remove(parte.c_str());
    for (const Fichero &f : p->ficheros) {
        std::string r = dir_bajados() + "/" + f.nombre;
        if (util::tam(r) != f.tam || util::sha256_fichero(r) != f.sha256) { error = "el programa del juego no ha quedado bien desempaquetado (" + f.nombre + ")"; return false; }
#ifndef _WIN32
        ::chmod(r.c_str(), 0755);
#endif
    }
    util::escribir(dir_bajados() + "/" + p->id + ".ok", p->sha256);
    return true;
}

std::string ruta(const std::string &programa) {
    std::string n = nombre_fichero(programa);
    const Paquete *p = busca(paquete_de(programa));
    if (p) {
        if (bajado(*p)) return dir_bajados() + "/" + n;
        if (!incluido(*p)) return "";
    }
    std::string r = dir_incluidos() + "/" + n;
    return util::existe(r) ? r : "";
}

std::vector<std::string> orden(const std::string &programa) {
#ifdef _WIN32
    return {util::exe_propio(), "--programa", programa};
#else
    return {ruta(programa)};
#endif
}

}   // namespace programas
