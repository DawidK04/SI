import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from mpl_toolkits.mplot3d import Axes3D


def gauss_mf(x: np.ndarray, mean: float, sigma: float) -> np.ndarray:
    return np.exp(-0.5 * ((x - mean) / sigma) ** 2)


class FuzzyIrrigationController:

    def __init__(self) -> None:
        self.weights = {
            "moisture": 1.00,
            "temp": 0.70,
            "sun": 0.40,
        }

        self.moisture_mfs = {
            "dry": (15.0, 14.0),
            "moist": (50.0, 14.0),
            "wet": (85.0, 14.0),
        }
        self.temp_mfs = {
            "cool": (12.0, 6.0),
            "warm": (24.0, 6.0),
            "hot": (35.0, 6.0),
        }
        self.sun_mfs = {
            "low": (15.0, 18.0),
            "medium": (50.0, 18.0),
            "high": (85.0, 18.0),
        }

        self.out_universe = np.linspace(0.0, 100.0, 401)
        self.out_mfs = {
            "none": gauss_mf(self.out_universe, mean=0.0, sigma=8.0),
            "low": gauss_mf(self.out_universe, mean=28.0, sigma=10.0),
            "medium": gauss_mf(self.out_universe, mean=60.0, sigma=11.0),
            "high": gauss_mf(self.out_universe, mean=92.0, sigma=10.0),
        }

        self.rules = [
            ("dry", "hot", "high", "high"),
            ("dry", "hot", "medium", "high"),
            ("dry", "hot", "low", "medium"),
            ("dry", "warm", "high", "high"),
            ("dry", "warm", "medium", "medium"),
            ("dry", "warm", "low", "medium"),
            ("dry", "cool", "high", "medium"),
            ("dry", "cool", "medium", "medium"),
            ("dry", "cool", "low", "low"),
            ("moist", "hot", "high", "medium"),
            ("moist", "hot", "medium", "low"),
            ("moist", "hot", "low", "low"),
            ("moist", "warm", "high", "low"),
            ("moist", "warm", "medium", "low"),
            ("moist", "warm", "low", "none"),
            ("moist", "cool", "high", "low"),
            ("moist", "cool", "medium", "none"),
            ("moist", "cool", "low", "none"),
            ("wet", "hot", "high", "low"),
            ("wet", "hot", "medium", "none"),
            ("wet", "hot", "low", "none"),
            ("wet", "warm", "high", "none"),
            ("wet", "warm", "medium", "none"),
            ("wet", "warm", "low", "none"),
            ("wet", "cool", "high", "none"),
            ("wet", "cool", "medium", "none"),
            ("wet", "cool", "low", "none"),
        ]

    def fuzzify(self, moisture: float, temp: float, sun: float) -> dict[str, dict[str, float]]:
        m_arr = np.array([moisture], dtype=float)
        t_arr = np.array([temp], dtype=float)
        s_arr = np.array([sun], dtype=float)

        return {
            "moisture": {
                k: float(self.weights["moisture"] * gauss_mf(m_arr, *params)[0])
                for k, params in self.moisture_mfs.items()
            },
            "temp": {
                k: float(self.weights["temp"] * gauss_mf(t_arr, *params)[0])
                for k, params in self.temp_mfs.items()
            },
            "sun": {
                k: float(self.weights["sun"] * gauss_mf(s_arr, *params)[0])
                for k, params in self.sun_mfs.items()
            },
        }

    def infer_and_defuzzify(self, moisture: float, temp: float, sun: float) -> float:
        fuzz = self.fuzzify(moisture, temp, sun)

        aggregated = np.zeros_like(self.out_universe)
        for m_term, t_term, s_term, out_term in self.rules:
            firing_strength = min(
                fuzz["moisture"][m_term],
                fuzz["temp"][t_term],
                fuzz["sun"][s_term],
            )
            if firing_strength > 0.0:
                clipped_out = np.minimum(self.out_mfs[out_term], firing_strength)
                aggregated = np.maximum(aggregated, clipped_out)

        area = np.trapezoid(aggregated, self.out_universe)
        if area <= 1e-12:
            return 0.0
        centroid = np.trapezoid(self.out_universe * aggregated, self.out_universe) / area
        return float(np.clip(centroid, 0.0, 100.0))

    def evaluate_grid(
        self,
        moisture_vals: np.ndarray,
        temp_vals: np.ndarray,
        fixed_sun: float,
    ) -> np.ndarray:
        M, T = np.meshgrid(moisture_vals, temp_vals, indexing="ij")
        Z = np.zeros_like(M, dtype=float)
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                Z[i, j] = self.infer_and_defuzzify(M[i, j], T[i, j], fixed_sun)
        return Z


def plot_3d_surfaces(controller: FuzzyIrrigationController) -> None:
    moisture_grid = np.linspace(0.0, 100.0, 35)
    temp_grid = np.linspace(5.0, 40.0, 35)
    M, T = np.meshgrid(moisture_grid, temp_grid, indexing="ij")

    norm = Normalize(vmin=0.0, vmax=100.0)
    sun_levels = [15.0, 50.0, 85.0]
    fig, axes = plt.subplots(1, 3, figsize=(18, 5.5), subplot_kw={"projection": "3d"})

    surf = None
    for ax, sun_val in zip(axes, sun_levels):
        Z = controller.evaluate_grid(moisture_grid, temp_grid, fixed_sun=sun_val)
        surf = ax.plot_surface(
            M,
            T,
            Z,
            cmap="viridis",
            norm=norm,
            edgecolor="none",
            alpha=0.92,
        )
        ax.set_title(f"Nasłonecznienie = {sun_val:.0f}%")
        ax.set_xlabel("Wilgotność gleby (%)")
        ax.set_ylabel("Temperatura (°C)")
        ax.set_zlabel("Podlewanie (%)")
        ax.set_zlim(0, 100)
        ax.view_init(elev=25, azim=-135)

    cbar = fig.colorbar(surf, ax=axes, shrink=0.6, pad=0.08)
    cbar.set_label("Podlewanie (%)")

    plt.suptitle(
        "Charakterystyka sterownika nawadniania (wagi: wilgotność 1.0, temp. 0.7, słońce 0.4)",
        fontsize=13,
    )
    plt.show()


if __name__ == "__main__":
    ctrl = FuzzyIrrigationController()

    samples = [
        (15.0, 34.0, 90.0),
        (20.0, 14.0, 15.0),
        (50.0, 24.0, 50.0),
        (85.0, 18.0, 20.0),
    ]
    for m, t, s in samples:
        out = ctrl.infer_and_defuzzify(m, t, s)
        print(f"Wilgotność={m:4.1f}%, Temp={t:4.1f}°C, Słońce={s:4.1f}% -> Podlewanie={out:5.2f}%")

    plot_3d_surfaces(ctrl)
