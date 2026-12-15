import math
import random
import pygame
from pygame.math import Vector2

WIDTH, HEIGHT = 1280, 760
FPS = 60
NUM_BOIDS = 90

BG_COLOR = (18, 22, 30)
BOID_COLOR = (100, 210, 255)
BOID_OUTLINE = (220, 245, 255)
HIGHLIGHT_COLOR = (255, 195, 65)
NEIGHBOR_LINE_COLOR = (90, 230, 140)
OBSTACLE_COLOR = (220, 85, 95)
OBSTACLE_BORDER = (255, 145, 155)
TEXT_COLOR = (235, 240, 245)
HUD_BG = (28, 34, 46, 210)


class Obstacle:
    def __init__(self, x: float, y: float, radius: float = 32.0):
        self.pos = Vector2(x, y)
        self.radius = radius


class Boid:
    def __init__(self, x: float, y: float):
        self.pos = Vector2(x, y)
        angle = random.uniform(0, 2 * math.pi)
        initial_speed = random.uniform(130.0, 190.0)
        self.vel = Vector2(math.cos(angle), math.sin(angle)) * initial_speed

        self.min_speed = 95.0
        self.max_speed = 230.0
        self.max_accel = 340.0
        self.max_turn_rate = 190.0

        self.weight_cohesion = 1.05
        self.weight_separation = 1.65
        self.weight_alignment = 1.15
        self.weight_obstacle = 2.80

        self.current_neighbors: list["Boid"] = []

    def is_in_fov(self, to_other: Vector2, dist: float, fov_deg: float) -> bool:
        if dist <= 1e-6 or self.vel.length_squared() <= 1e-8:
            return False
        if fov_deg >= 360.0:
            return True

        forward = self.vel.normalize()
        direction = to_other / dist
        cos_angle = max(-1.0, min(1.0, forward.dot(direction)))
        cos_half_fov = math.cos(math.radians(fov_deg * 0.5))
        return cos_angle >= cos_half_fov

    def get_neighbors(
        self,
        boids: list["Boid"],
        metric: str,
        radius: float,
        k_neighbors: int,
        fov_deg: float,
    ) -> list[tuple["Boid", float]]:
        visible_candidates: list[tuple["Boid", float]] = []

        for other in boids:
            if other is self:
                continue
            to_other = other.pos - self.pos
            dist = to_other.length()

            if not self.is_in_fov(to_other, dist, fov_deg):
                continue

            if metric in ("radius", "hybrid") and dist > radius:
                continue

            visible_candidates.append((other, dist))

        if metric == "radius":
            return visible_candidates

        visible_candidates.sort(key=lambda item: item[1])
        return visible_candidates[: max(1, k_neighbors)]

    def _steer_towards(self, desired_dir: Vector2) -> Vector2:
        if desired_dir.length_squared() <= 1e-8:
            return Vector2(0, 0)
        desired_vel = desired_dir.normalize() * self.max_speed
        steer = desired_vel - self.vel
        if steer.length() > self.max_accel:
            steer.scale_to_length(self.max_accel)
        return steer

    def compute_forces(
        self,
        boids: list["Boid"],
        obstacles: list[Obstacle],
        metric: str,
        radius: float,
        k_neighbors: int,
        fov_deg: float,
    ) -> Vector2:
        neighbors = self.get_neighbors(boids, metric, radius, k_neighbors, fov_deg)
        self.current_neighbors = [n for n, _ in neighbors]

        separation_radius = min(48.0, radius * 0.55)
        accel = Vector2(0, 0)

        if neighbors:
            center_of_mass = Vector2(0, 0)
            avg_velocity = Vector2(0, 0)
            sep_force = Vector2(0, 0)
            sep_count = 0

            for other, dist in neighbors:
                center_of_mass += other.pos
                avg_velocity += other.vel

                if 1e-6 < dist < separation_radius:
                    diff = self.pos - other.pos
                    sep_force += diff.normalize() / max(dist / separation_radius, 0.15)
                    sep_count += 1

            count = len(neighbors)
            center_of_mass /= count
            avg_velocity /= count

            cohesion_steer = self._steer_towards(center_of_mass - self.pos)
            alignment_steer = self._steer_towards(avg_velocity)
            separation_steer = (
                self._steer_towards(sep_force / sep_count) if sep_count > 0 else Vector2(0, 0)
            )

            accel += cohesion_steer * self.weight_cohesion
            accel += alignment_steer * self.weight_alignment
            accel += separation_steer * self.weight_separation

        obs_force = Vector2(0, 0)
        for obs in obstacles:
            to_boid = self.pos - obs.pos
            dist_center = to_boid.length()
            safe_dist = obs.radius + 45.0
            if 1e-6 < dist_center < safe_dist:
                penetration = (safe_dist - dist_center) / safe_dist
                obs_force += to_boid.normalize() * (penetration * 2.5)

        if obs_force.length_squared() > 1e-8:
            accel += self._steer_towards(obs_force) * self.weight_obstacle

        margin = 65.0
        wall_force = Vector2(0, 0)
        if self.pos.x < margin:
            wall_force.x += (margin - self.pos.x) / margin
        elif self.pos.x > WIDTH - margin:
            wall_force.x -= (self.pos.x - (WIDTH - margin)) / margin

        if self.pos.y < margin:
            wall_force.y += (margin - self.pos.y) / margin
        elif self.pos.y > HEIGHT - margin:
            wall_force.y -= (self.pos.y - (HEIGHT - margin)) / margin

        if wall_force.length_squared() > 1e-8:
            accel += self._steer_towards(wall_force) * 2.2

        if accel.length() > self.max_accel:
            accel.scale_to_length(self.max_accel)

        return accel

    def update(self, accel: Vector2, dt: float) -> None:
        desired_vel = self.vel + accel * dt
        speed = desired_vel.length()
        if speed < 1e-6:
            desired_vel = self.vel
            speed = desired_vel.length()
        speed = max(self.min_speed, min(self.max_speed, speed))

        current_deg = math.degrees(math.atan2(self.vel.y, self.vel.x))
        target_deg = math.degrees(math.atan2(desired_vel.y, desired_vel.x))
        angle_diff = (target_deg - current_deg + 180.0) % 360.0 - 180.0

        max_step_deg = self.max_turn_rate * dt
        clamped_diff = max(-max_step_deg, min(max_step_deg, angle_diff))
        new_rad = math.radians(current_deg + clamped_diff)

        self.vel = Vector2(math.cos(new_rad), math.sin(new_rad)) * speed
        self.pos += self.vel * dt

        self.pos.x = max(5.0, min(WIDTH - 5.0, self.pos.x))
        self.pos.y = max(5.0, min(HEIGHT - 5.0, self.pos.y))

    def draw(self, surface: pygame.Surface, is_highlighted: bool = False) -> None:
        angle = math.atan2(self.vel.y, self.vel.x)
        forward = Vector2(math.cos(angle), math.sin(angle))
        right = Vector2(-forward.y, forward.x)

        size = 12.0 if is_highlighted else 9.5
        tip = self.pos + forward * (size * 1.45)
        left_wing = self.pos - forward * size + right * (size * 0.72)
        tail_notch = self.pos - forward * (size * 0.55)
        right_wing = self.pos - forward * size - right * (size * 0.72)

        points = [tip, left_wing, tail_notch, right_wing]
        fill = HIGHLIGHT_COLOR if is_highlighted else BOID_COLOR
        pygame.draw.polygon(surface, fill, points)
        pygame.draw.polygon(surface, BOID_OUTLINE, points, 1)


def draw_fov_debug(
    surface: pygame.Surface,
    boid: Boid,
    metric: str,
    radius: float,
    fov_deg: float,
) -> None:
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    center = (int(boid.pos.x), int(boid.pos.y))
    vis_radius = int(radius if metric in ("radius", "hybrid") else 220)

    if metric in ("radius", "hybrid"):
        pygame.draw.circle(overlay, (100, 210, 255, 65), center, vis_radius, 1)

    heading_deg = math.degrees(math.atan2(boid.vel.y, boid.vel.x))
    half_fov = fov_deg * 0.5
    steps = max(12, int(fov_deg // 5))
    cone_points = [center]
    for i in range(steps + 1):
        deg = heading_deg - half_fov + (fov_deg * i / steps)
        rad = math.radians(deg)
        px = boid.pos.x + math.cos(rad) * vis_radius
        py = boid.pos.y + math.sin(rad) * vis_radius
        cone_points.append((int(px), int(py)))

    if len(cone_points) >= 3:
        pygame.draw.polygon(overlay, (255, 195, 65, 34), cone_points)
        pygame.draw.lines(overlay, (255, 195, 65, 110), True, cone_points, 1)

    surface.blit(overlay, (0, 0))

    for neighbor in boid.current_neighbors:
        pygame.draw.line(surface, NEIGHBOR_LINE_COLOR, boid.pos, neighbor.pos, 1)


def create_initial_state() -> tuple[list[Boid], list[Obstacle]]:
    boids = [
        Boid(random.uniform(100, WIDTH - 100), random.uniform(100, HEIGHT - 100))
        for _ in range(NUM_BOIDS)
    ]
    obstacles = [
        Obstacle(WIDTH * 0.33, HEIGHT * 0.45, 36.0),
        Obstacle(WIDTH * 0.67, HEIGHT * 0.55, 42.0),
    ]
    return boids, obstacles


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Symulacja Boidów — Inteligencja Roju")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas", 15)

    metrics = ["radius", "knn", "hybrid"]
    metric_labels = {
        "radius": "Odległość (promień R)",
        "knn": "kNN (k najbliższych sąsiadów)",
        "hybrid": "Mieszana (promień R + kNN)",
    }

    metric_idx = 2
    search_radius = 125.0
    k_neighbors = 7
    fov_deg = 120.0
    show_debug = True
    paused = False

    boids, obstacles = create_initial_state()

    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_m:
                    metric_idx = (metric_idx + 1) % len(metrics)
                elif event.key == pygame.K_1:
                    k_neighbors = max(1, k_neighbors - 1)
                elif event.key == pygame.K_2:
                    k_neighbors = min(30, k_neighbors + 1)
                elif event.key == pygame.K_3:
                    search_radius = max(40.0, search_radius - 15.0)
                elif event.key == pygame.K_4:
                    search_radius = min(320.0, search_radius + 15.0)
                elif event.key == pygame.K_5:
                    fov_deg = max(30.0, fov_deg - 15.0)
                elif event.key == pygame.K_6:
                    fov_deg = min(360.0, fov_deg + 15.0)
                elif event.key == pygame.K_v:
                    show_debug = not show_debug
                elif event.key == pygame.K_r:
                    boids, obstacles = create_initial_state()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = pygame.mouse.get_pos()
                if event.button == 1:
                    obstacles.append(Obstacle(mx, my, 34.0))
                elif event.button == 3 and obstacles:
                    click_pos = Vector2(mx, my)
                    nearest = min(obstacles, key=lambda o: o.pos.distance_to(click_pos))
                    if nearest.pos.distance_to(click_pos) < 120.0:
                        obstacles.remove(nearest)

        current_metric = metrics[metric_idx]

        if not paused:
            accelerations = [
                b.compute_forces(boids, obstacles, current_metric, search_radius, k_neighbors, fov_deg)
                for b in boids
            ]
            for boid, accel in zip(boids, accelerations):
                boid.update(accel, dt)

        screen.fill(BG_COLOR)

        if show_debug and boids:
            draw_fov_debug(screen, boids[0], current_metric, search_radius, fov_deg)

        for obs in obstacles:
            pos_int = (int(obs.pos.x), int(obs.pos.y))
            pygame.draw.circle(screen, OBSTACLE_COLOR, pos_int, int(obs.radius))
            pygame.draw.circle(screen, OBSTACLE_BORDER, pos_int, int(obs.radius), 2)

        for idx, boid in enumerate(boids):
            boid.draw(screen, is_highlighted=(show_debug and idx == 0))

        hud_lines = [
            f"FPS: {clock.get_fps():5.1f} | Boidy: {len(boids)} | Stan: {'PAUZA' if paused else 'AKTYWNY'}",
            f"[M] Metryka: {metric_labels[current_metric]}",
            f"[1/2] k = {k_neighbors}   [3/4] Promień R = {int(search_radius)} px   [5/6] Kąt widzenia FOV = {int(fov_deg)}°",
            "[V] Podgląd FOV i sąsiadów | [LPM/PPM] Dodaj/usuń przeszkodę | [SPACJA] Pauza | [R] Reset",
        ]

        hud_surface = pygame.Surface((WIDTH - 24, 96), pygame.SRCALPHA)
        hud_surface.fill(HUD_BG)
        screen.blit(hud_surface, (12, 10))

        for i, line in enumerate(hud_lines):
            txt = font.render(line, True, TEXT_COLOR)
            screen.blit(txt, (22, 18 + i * 21))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
