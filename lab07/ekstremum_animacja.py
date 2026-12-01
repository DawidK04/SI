import matplotlib.animation as animation
import matplotlib.pyplot as plt
import numpy as np
import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)


def parsuj_funkcje(wzor: str):
    if "=" in wzor:
        wzor = wzor.split("=", 1)[1].strip()

    x_sym = sp.Symbol("x")
    transformacje = standard_transformations + (
        implicit_multiplication_application,
        convert_xor,
    )

    try:
        wyrazenie = parse_expr(wzor, transformations=transformacje)
    except Exception as e:
        raise ValueError(f"Błąd składni we wzorze funkcji: {e}")

    nieznane_symbole = wyrazenie.free_symbols - {x_sym}
    if nieznane_symbole:
        raise ValueError(
            f"Wykryto nieobsługiwane zmienne: {nieznane_symbole}. Użyj wyłącznie zmiennej 'x'."
        )

    f_raw = sp.lambdify(x_sym, wyrazenie, modules=["numpy"])

    def f(x_val):
        wynik = f_raw(x_val)
        if np.ndim(x_val) > 0:
            arr = np.asarray(wynik, dtype=float)
            if arr.ndim == 0:
                return np.full_like(x_val, arr, dtype=float)
            return arr
        return float(wynik)

    return f, sp.latex(wyrazenie)


def pobierz_parametry():
    print("=== KONFIGURACJA POSZUKIWANIA EKSTREMUM ===")

    wzor = (
        input("Podaj wzór funkcji [domyślnie: x^2 - 10*cos(2*pi*x) + x/5]: ").strip()
        or "x^2 - 10*cos(2*pi*x) + x/5"
    )
    f, wzor_latex = parsuj_funkcje(wzor)

    a_str = input("Początek przedziału a [domyślnie: -5]: ").strip() or "-5"
    b_str = input("Koniec przedziału b [domyślnie: 5]: ").strip() or "5"
    a, b = float(a_str), float(b_str)
    if a >= b:
        raise ValueError("Początek przedziału 'a' musi być mniejszy od końca 'b'.")

    typ_ekstremum = (
        input("Rodzaj ekstremum (min / max) [domyślnie: min]: ").strip().lower()
        or "min"
    )
    if typ_ekstremum not in ("min", "max", "minimum", "maksimum"):
        raise ValueError("Wybierz 'min' lub 'max'.")
    szukaj_max = typ_ekstremum in ("max", "maksimum")

    algorytm = (
        input("Algorytm (1 - Hill Climbing, 2 - Symulowane wyżarzanie) [domyślnie: 2]: ").strip()
        or "2"
    )
    if algorytm not in ("1", "2"):
        raise ValueError("Wybierz 1 lub 2.")

    strategia = None
    if algorytm == "2":
        strategia = (
            input("Strategia ochładzania (1 - geometryczna, 2 - liniowa) [domyślnie: 1]: ").strip()
            or "1"
        )
        if strategia not in ("1", "2"):
            raise ValueError("Wybierz 1 (geometryczna) lub 2 (liniowa).")

    return f, wzor_latex, a, b, szukaj_max, algorytm, strategia


def hill_climbing(f, a: float, b: float, szukaj_max: bool, kroki: int = 200):
    znak = -1.0 if szukaj_max else 1.0
    cel = lambda x: znak * f(x)

    curr_x = np.random.uniform(a, b)
    curr_y = f(curr_x)
    best_x, best_y = curr_x, curr_y

    promien_sasiedztwa = 0.015 * (b - a)
    historia = []

    for krok in range(kroki + 1):
        historia.append({
            "krok": krok,
            "curr_x": curr_x,
            "curr_y": curr_y,
            "best_x": best_x,
            "best_y": best_y,
            "temp": None,
        })

        cand_x = np.clip(curr_x + np.random.uniform(-promien_sasiedztwa, promien_sasiedztwa), a, b)
        if cel(cand_x) < cel(curr_x):
            curr_x = cand_x
            curr_y = f(curr_x)
            best_x, best_y = curr_x, curr_y

    return historia


def symulowane_wyzarzanie(
    f,
    a: float,
    b: float,
    szukaj_max: bool,
    strategia: str = "1",
    kroki: int = 300,
    T0: float = 25.0,
    T_min: float = 0.001,
):
    znak = -1.0 if szukaj_max else 1.0
    cel = lambda x: znak * f(x)

    curr_x = np.random.uniform(a, b)
    curr_y = f(curr_x)
    best_x, best_y = curr_x, curr_y

    alpha = (T_min / T0) ** (1.0 / kroki)
    historia = []

    for krok in range(kroki + 1):
        if strategia == "1":
            T = T0 * (alpha ** krok)
        else:
            T = max(0.0, T0 * (1.0 - krok / kroki))

        historia.append({
            "krok": krok,
            "curr_x": curr_x,
            "curr_y": curr_y,
            "best_x": best_x,
            "best_y": best_y,
            "temp": T,
        })

        zasieg = (0.35 * (b - a) * (T / T0)) + (0.01 * (b - a))
        cand_x = np.clip(curr_x + np.random.uniform(-zasieg, zasieg), a, b)
        cand_y = f(cand_x)

        delta = cel(cand_x) - cel(curr_x)

        if delta < 0 or (T > 0 and np.random.rand() < np.exp(-delta / T)):
            curr_x = cand_x
            curr_y = cand_y

            if cel(curr_x) < cel(best_x):
                best_x = curr_x
                best_y = curr_y

    return historia


def uruchom_animacje(f, wzor_latex: str, a: float, b: float, szukaj_max: bool, algorytm: str, strategia: str, historia: list):
    fig, ax = plt.subplots(figsize=(10, 5.5))

    x_siatka = np.linspace(a, b, 1200)
    y_siatka = f(x_siatka)

    ax.plot(x_siatka, y_siatka, color="#5c6bc0", linewidth=1.8, label=f"$f(x) = {wzor_latex}$")
    ax.grid(True, linestyle="-", alpha=0.35)
    ax.set_xlim(a, b)

    margines_y = 0.12 * (np.nanmax(y_siatka) - np.nanmin(y_siatka) or 1.0)
    ax.set_ylim(np.nanmin(y_siatka) - margines_y, np.nanmax(y_siatka) + margines_y)
    ax.set_xlabel("x")
    ax.set_ylabel("y = f(x)")

    nazwa_alg = (
        "Hill Climbing"
        if algorytm == "1"
        else f"Symulowane wyżarzanie ({'geometryczne' if strategia == '1' else 'liniowe'})"
    )
    cel_tekst = "MAKSIMUM" if szukaj_max else "MINIMUM"
    ax.set_title(f"{nazwa_alg} — poszukiwanie {cel_tekst} na [{a}, {b}]")

    linia_pionowa = ax.axvline(historia[0]["curr_x"], color="#d32f2f", linewidth=1.6, alpha=0.85)
    punkt_biezacy, = ax.plot([], [], "ro", markersize=7, label="Aktualny stan (x, y)")
    punkt_najlepszy, = ax.plot([], [], "g*", markersize=13, label="Najlepsze znalezione ekstremum")

    info_tekst = ax.text(
        0.02,
        0.96,
        "",
        transform=ax.transAxes,
        verticalalignment="top",
        fontsize=10.5,
        bbox=dict(boxstyle="round,pad=0.4", facecolor="white", alpha=0.85, edgecolor="#cccccc"),
    )

    ax.legend(loc="upper right")

    def aktualizuj(klatka):
        stan = historia[klatka]
        cx, cy = stan["curr_x"], stan["curr_y"]
        bx, by = stan["best_x"], stan["best_y"]

        linia_pionowa.set_xdata([cx, cx])
        punkt_biezacy.set_data([cx], [cy])
        punkt_najlepszy.set_data([bx], [by])

        naglowek_temp = f"Temperatura: {stan['temp']:.3f}\n" if stan["temp"] is not None else ""
        info_tekst.set_text(
            f"{naglowek_temp}"
            f"Krok: {stan['krok']} / {len(historia) - 1}\n"
            f"Aktualnie: x = {cx:.4f}, y = {cy:.4f}\n"
            f"Najlepsze: x = {bx:.5f}, y = {by:.5f}"
        )
        return linia_pionowa, punkt_biezacy, punkt_najlepszy, info_tekst

    anim = animation.FuncAnimation(
        fig,
        aktualizuj,
        frames=len(historia),
        interval=35,
        blit=False,
        repeat=False,
    )

    plt.tight_layout()
    plt.show()
    return anim


def main():
    try:
        f, wzor_latex, a, b, szukaj_max, algorytm, strategia = pobierz_parametry()
    except ValueError as err:
        print(f"\n[Błąd danych wejściowych]: {err}")
        return

    if algorytm == "1":
        historia = hill_climbing(f, a, b, szukaj_max, kroki=200)
    else:
        historia = symulowane_wyzarzanie(f, a, b, szukaj_max, strategia=strategia, kroki=300, T0=25.0)

    wynik = historia[-1]
    rodzaj = "maksimum" if szukaj_max else "minimum"
    print("\n=== WYNIK KOŃCOWY ===")
    print(f"Znalezione {rodzaj}:")
    print(f"  Argument x = {wynik['best_x']:.6f}")
    print(f"  Wartość  y = {wynik['best_y']:.6f}")

    _animacja = uruchom_animacje(f, wzor_latex, a, b, szukaj_max, algorytm, strategia, historia)


if __name__ == "__main__":
    main()
