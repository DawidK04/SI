import os
import numpy as np
import matplotlib.pyplot as plt


P = np.array([
    [1, -3, -4],
    [1, -2,  1],
    [1,  0,  1],
    [1,  2,  2],
    [1, -2, -4],
    [1,  0, -2],
    [1,  2,  1],
    [1,  3, -4],
], dtype=float)

T = np.array([-1, -1, -1, -1, 1, 1, 1, 1], dtype=int)


def aktywacja(x: float) -> int:
    return 1 if x >= 0 else -1


def rysuj_stan(P, T, w, tytul, sciezka_zapisu=None, pokaz=False, aktywny_punkt=None):
    fig, ax = plt.subplots(figsize=(6, 5))

    klasa_minus = P[T == -1]
    klasa_plus = P[T == 1]

    ax.scatter(
        klasa_minus[:, 1], klasa_minus[:, 2],
        color="crimson", marker="o", s=80, label="Klasa -1"
    )
    ax.scatter(
        klasa_plus[:, 1], klasa_plus[:, 2],
        color="forestgreen", marker="s", s=80, label="Klasa +1"
    )

    if aktywny_punkt is not None:
        ax.scatter(
            [aktywny_punkt[1]], [aktywny_punkt[2]],
            facecolors="none", edgecolors="orange", s=220, linewidths=2.2,
            label="Próbka powodująca zmianę"
        )

    x_min, x_max = -4.5, 4.5
    y_min, y_max = -5.5, 3.5

    if abs(w[2]) > 1e-9:
        x_vals = np.linspace(x_min, x_max, 200)
        y_vals = -(w[1] * x_vals + w[0]) / w[2]
        ax.plot(x_vals, y_vals, color="royalblue", linewidth=2, label="Prosta separująca")
    elif abs(w[1]) > 1e-9:
        x_pion = -w[0] / w[1]
        ax.axvline(x_pion, color="royalblue", linewidth=2, label="Prosta separująca")
    else:
        ax.text(
            0, -1, "Brak prostej (w₁ = w₂ = 0)",
            ha="center", va="center", color="gray"
        )

    ax.axhline(0, color="gray", linewidth=0.6)
    ax.axvline(0, color="gray", linewidth=0.6)
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)
    ax.set_xlabel("x₁")
    ax.set_ylabel("x₂")
    ax.set_title(tytul)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()

    if sciezka_zapisu is not None:
        fig.savefig(sciezka_zapisu, dpi=120)

    if pokaz:
        plt.show()
    plt.close(fig)


def ucz_perceptron(
    P,
    T,
    eta=0.5,
    max_epok=1000,
    folder_wykresow="wykresy_perceptron",
    seed=42,
):
    os.makedirs(folder_wykresow, exist_ok=True)
    rng = np.random.default_rng(seed)

    w = rng.uniform(-1.0, 1.0, size=P.shape[1])
    krok = 0

    print(f"Wagi początkowe: {np.round(w, 3)}")
    rysuj_stan(
        P, T, w,
        tytul=f"Start (krok 0) | w = {np.round(w, 2)}",
        sciezka_zapisu=os.path.join(folder_wykresow, f"krok_{krok:03d}_start.png"),
    )

    for epoka in range(1, max_epok + 1):
        kolejnosc = rng.permutation(len(P))
        bledy_w_epoce = 0

        for idx in kolejnosc:
            p = P[idx]
            t = T[idx]

            net = np.dot(w, p)
            y = aktywacja(net)

            if y != t:
                bledy_w_epoce += 1
                blad = t - y
                w = w + eta * blad * p
                krok += 1

                print(
                    f"Epoka {epoka:3d} | Krok {krok:3d} | "
                    f"p{idx + 1}={p.astype(int).tolist()} | t={t:2d}, y={y:2d} | "
                    f"nowe w = {np.round(w, 3)}"
                )
                rysuj_stan(
                    P, T, w,
                    tytul=f"Epoka {epoka}, krok {krok} | w = {np.round(w, 2)}",
                    sciezka_zapisu=os.path.join(
                        folder_wykresow, f"krok_{krok:03d}_epoka_{epoka}.png"
                    ),
                    aktywny_punkt=p,
                )

        if bledy_w_epoce == 0:
            print(f"\nZakończono uczenie w epoce {epoka} (liczba modyfikacji wag: {krok}).")
            break
    else:
        print(f"\nOsiągnięto limit {max_epok} epok bez pełnej klasyfikacji (modyfikacji: {krok}).")

    rysuj_stan(
        P, T, w,
        tytul=f"Wynik końcowy (krok {krok}) | w = {np.round(w, 2)}",
        sciezka_zapisu=os.path.join(folder_wykresow, "wynik_koncowy.png"),
        pokaz=True,
    )
    return w


if __name__ == "__main__":
    w_koncowe = ucz_perceptron(P, T, eta=0.5, max_epok=1000, seed=42)

    print("\nWeryfikacja na zbiorze uczącym:")
    for i, (p, t) in enumerate(zip(P, T), start=1):
        net = np.dot(w_koncowe, p)
        y = aktywacja(net)
        print(f"p{i} = {p.astype(int).tolist()} -> net = {net:6.2f}, y = {y:2d}, t = {t:2d}")
