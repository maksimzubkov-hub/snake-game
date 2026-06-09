"""
Kõik mängu käivitamiseks vajalik loogika asub siin.

Algne kood: sharktrexer (GitHub)
Muudatused ja eesti keele kommentaarid lisatud projekti raames.

Lisatud funktsioonid:
1. Taustamuusika (pygame.mixer)
2. Surma heliefekt
3. Punktide kogumise heliefekt
4. Eriline võimendi-toiduobjekt (rohkem puuvilju korraga)
5. Erinevad puuviljade kujud (ring, kolmnurk, täht) vastavalt tüübile
"""

import sys, random, pygame, time, math, ctypes

# Mängu initsialiseerimine
pygame.init()
# Helimikseri initsialiseerimine
pygame.mixer.init()

# Kohandatud ikooni seadistamine
myappid = 'Sydock.Snake_Game.2024'
ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)

# Akna laius ja kõrgus pikslites
WIN_X = 800
WIN_Y = 600

# Mängu nimi
GAME_NAME = 'Mr.Snake\'s Insatiable Appetite'
# Kaadrisagedus
fps = 30

# Fondid
font = pygame.font.SysFont('subscribe', 40)
sub_font = pygame.font.SysFont('subscribe', 30)

# Värvid
BLACK = (25, 25, 25)
WHITE = (225, 225, 225)
GREEN = (0, 255, 0)
CYAN = (0, 255, 255)
BLUE = (0, 0, 255)
PINK = (235, 28, 228)
ORANGE = (255, 128, 0)
VIOLET = (128, 0, 255)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)
GOLD = (255, 215, 0)

# Vikerkaare värvide loend
RAINBOW = [RED, ORANGE, YELLOW, GREEN, CYAN, BLUE, VIOLET]
# Kohandatud sündmus vikerkaare režiimi lõpetamiseks
DISABLE_RAINBOW_MODE = pygame.event.custom_type()
# Vikerkaare kestus millisekundites
RAINBOW_TIME_DURATION = 5000
# Vikerkaare punktikordaja
RAINBOW_SCORE_MULT = 2

# Mänguakna initsialiseerimine
WIN = pygame.display.set_mode((WIN_X, WIN_Y))
# Akna pealkiri
pygame.display.set_caption(GAME_NAME)

# Puuviljade arv ja tüübid
UNIQUE_FRUIT_TYPES = 7  # Lisasime tüübi 7 (võimendi)
MAX_FRUIT = 15

# --- HELIDE GENEREERIMINE ---
# Loome lihtsad helid pygame.sndarray abil ilma väliste failideta

def _make_sound(freq, duration_ms, volume=0.3, wave='sine'):
    """Genereerib lihtsa heli antud sageduse ja kestusega."""
    sample_rate = 44100  # Näidiste arv sekundis
    n_samples = int(sample_rate * duration_ms / 1000)  # Näidiste koguarv
    buf = pygame.sndarray.make_sound(
        __import__('numpy').array(
            [int(32767 * volume * (
                math.sin(2 * math.pi * freq * t / sample_rate) if wave == 'sine'
                else (1 if math.sin(2 * math.pi * freq * t / sample_rate) > 0 else -1)
            )) for t in range(n_samples)],
            dtype=__import__('numpy').int16
        )
    )
    return buf

# Proovime helisid genereerida, kui numpy pole saadaval, jätame vahele
try:
    import numpy as np

    def generate_beep(freq=440, duration_ms=100, volume=0.2):
        """Genereerib ühe beep-heli."""
        sample_rate = 44100
        n_samples = int(sample_rate * duration_ms / 1000)
        t = np.linspace(0, duration_ms / 1000, n_samples, False)
        wave = np.sin(2 * np.pi * freq * t) * volume * 32767
        stereo = np.column_stack([wave.astype(np.int16), wave.astype(np.int16)])
        return pygame.sndarray.make_sound(stereo)

    # Punktide kogumise heli - kõrge lühike piiks
    SCORE_SOUND = generate_beep(freq=880, duration_ms=80, volume=0.15)
    # Surma heli - madal pikk heli
    DEATH_SOUND = generate_beep(freq=150, duration_ms=400, volume=0.3)
    # Võimendi kogumise heli - kaks kiiret piiksu
    POWERUP_SOUND = generate_beep(freq=1200, duration_ms=120, volume=0.2)
    SOUNDS_AVAILABLE = True
except ImportError:
    # Kui numpy pole installitud, helid ei tööta
    SOUNDS_AVAILABLE = False
    SCORE_SOUND = None
    DEATH_SOUND = None
    POWERUP_SOUND = None

# Taustamuusika genereerimine ja mängimine
def start_background_music():
    """Käivitab lihtsa taustamuusika genereeritud lainete abil."""
    try:
        import numpy as np
        sample_rate = 44100
        # Lihtne ambient-meloodia nootidest
        notes = [261, 293, 329, 349, 392, 349, 329, 293]  # C D E F G F E D
        duration_per_note = 0.4  # Iga noodi kestus sekundites
        total_samples = int(sample_rate * duration_per_note * len(notes))
        full_wave = np.zeros(total_samples, dtype=np.float32)

        for i, freq in enumerate(notes):
            start = int(i * sample_rate * duration_per_note)
            end = int((i + 1) * sample_rate * duration_per_note)
            t = np.linspace(0, duration_per_note, end - start, False)
            # Pehmendame noodi algust ja lõppu
            envelope = np.ones(len(t))
            fade = int(len(t) * 0.1)
            envelope[:fade] = np.linspace(0, 1, fade)
            envelope[-fade:] = np.linspace(1, 0, fade)
            full_wave[start:end] = np.sin(2 * np.pi * freq * t) * envelope * 0.08

        stereo = np.column_stack([
            (full_wave * 32767).astype(np.int16),
            (full_wave * 32767).astype(np.int16)
        ])
        music_sound = pygame.sndarray.make_sound(stereo)
        music_sound.play(loops=-1)  # Kordame lõputult
    except Exception:
        pass  # Kui muusika genereerimine ebaõnnestub, jätkame ilma

# Käivitame taustamuusika
start_background_music()


def play_sound(sound):
    """Mängib helisignaali kui helid on saadaval."""
    if SOUNDS_AVAILABLE and sound is not None:
        sound.play()


def draw_fruit_shape(surface, color, pos, ftype):
    """
    Joonistab puuvilja erineva kujuga vastavalt tüübile.
    Tüüp 1: ruut (vaikimisi)
    Tüüp 2: ring
    Tüüp 3: kolmnurk
    Tüüp 4: täht (rombi kuju)
    Tüüp 5: ristkülik (lai)
    Tüüp 6: vikerkaare ring
    Tüüp 7: täht (võimendi)
    """
    x, y = pos[0], pos[1]
    size = 10  # Kuju põhisuurus

    if ftype == 1:
        # Tüüp 1: tavaline ruut - kahekordsed punktid
        pygame.draw.rect(surface, color, (x, y, size, size))

    elif ftype == 2:
        # Tüüp 2: ring - kiiruse suurendamine
        pygame.draw.circle(surface, color, (x + size // 2, y + size // 2), size // 2)

    elif ftype == 3:
        # Tüüp 3: kolmnurk - kiiruse vähendamine
        points = [(x + size // 2, y), (x, y + size), (x + size, y + size)]
        pygame.draw.polygon(surface, color, points)

    elif ftype == 4:
        # Tüüp 4: romb - uss lüheneb
        points = [(x + size // 2, y), (x + size, y + size // 2),
                  (x + size // 2, y + size), (x, y + size // 2)]
        pygame.draw.polygon(surface, color, points)

    elif ftype == 5:
        # Tüüp 5: lai ristkülik - uss kasvab kiiremini
        pygame.draw.rect(surface, color, (x - 2, y + 2, size + 4, size - 4))

    elif ftype == 7:
        # Tüüp 7: kaheksaharuline täht - VÕIMENDI (rohkem puuvilju)
        center_x = x + size // 2
        center_y = y + size // 2
        # Joonistame kaks ristküliku, mis moodustavad tähekuju
        pygame.draw.rect(surface, GOLD, (x, y + 3, size, size - 6))
        pygame.draw.rect(surface, GOLD, (x + 3, y, size - 6, size))
        # Väike kuldne keskpunkt
        pygame.draw.circle(surface, WHITE, (center_x, center_y), 2)


class Fruit():
    def __init__(self, pos, fType):
        # Puuvilja asukoht
        self.pos = pos
        # Puuvilja tüüp
        self.fType = fType
        # Vaikimisi värv
        self.color = VIOLET
        # Vikerkaare animatsiooni indeks
        self.rainIterator = 0.0

        # Värvid vastavalt tüübile
        if self.fType == 1:
            self.color = BLUE       # Sinine - kahekordsed punktid
        if self.fType == 2:
            self.color = CYAN       # Tsüaan - kiirus üles
        if self.fType == 3:
            self.color = ORANGE     # Oranž - kiirus alla
        if self.fType == 4:
            self.color = PINK       # Roosa - uss lüheneb
        if self.fType == 5:
            self.color = RED        # Punane - uss kasvab rohkem
        if self.fType == 6:
            self.color = "cycle"    # Vikerkaar - eriline režiim
        if self.fType == 7:
            self.color = GOLD       # Kuldne - võimendi (rohkem puuvilju)

    def getType(self):
        # Tagastab puuvilja tüübi
        return self.fType

    def collid(self, snake_pos):
        # Kontrollib kokkupõrget ussiga
        if pygame.Rect(snake_pos[0], snake_pos[1], 10, 10).colliderect(
                pygame.Rect(self.pos[0], self.pos[1], 10, 10)):
            return True
        return False

    def draw(self):
        # Joonistab puuvilja
        if self.color == "cycle":
            # Vikerkaare tsükkel tüübi 6 jaoks
            pygame.draw.rect(WIN, RAINBOW[math.floor(self.rainIterator)],
                             (self.pos[0], self.pos[1], 10, 10))
            self.rainIterator += 0.2
            if math.floor(self.rainIterator) >= len(RAINBOW):
                self.rainIterator = 0
        else:
            # Joonistame kuju vastavalt tüübile
            draw_fruit_shape(WIN, self.color, self.pos, self.fType)


# PEAMENÜÜ
def main_menu():
    # Sündmuste tsükkel peamenüüs
    while 1:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            # Klõps või klahvivajutus käivitab mängu
            if event.type == pygame.MOUSEBUTTONDOWN or event.type == pygame.KEYDOWN:
                main()

        WIN.fill(BLACK)  # Taust
        # Kuvame alustamise sõnumi
        main_menu_message = font.render('Vajuta midagi mängu alustamiseks!', True, WHITE)
        font_pos = main_menu_message.get_rect(center=(WIN_X // 2, WIN_Y // 2))
        WIN.blit(main_menu_message, font_pos)
        # Väike juhiste tekst
        hint = sub_font.render('Nool = liikumine | WASD = liikumine', True, CYAN)
        hint_pos = hint.get_rect(center=(WIN_X // 2, WIN_Y // 2 + 50))
        WIN.blit(hint, hint_pos)
        pygame.display.update()


# MÄNG LÄBI
def game_over(score):
    # Mängime surma helisignaali
    play_sound(DEATH_SOUND)

    # Mängu lõpu ekraani tsükkel
    while 1:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            # Klõpsuga naaseme peamenüüsse
            if event.type == pygame.MOUSEBUTTONDOWN:
                main_menu()

        WIN.fill(BLACK)  # Taust

        # Kuvame "MÄNG LÄBI" punases kirjas
        game_over_message = font.render('MÄNG LÄBI', True, RED)
        game_over_score = sub_font.render(f'Sinu skoor oli {score}', True, WHITE)
        continue_message = sub_font.render('Klõpsa uuesti proovimiseks!', True, CYAN)

        font_pos_message = game_over_message.get_rect(center=(WIN_X // 2, WIN_Y // 2))
        font_pos_score = game_over_score.get_rect(center=(WIN_X // 2, WIN_Y // 2 - 50))
        font_pos_continue = continue_message.get_rect(center=(WIN_X // 2, WIN_Y // 2 + 50))

        WIN.blit(game_over_message, font_pos_message)
        WIN.blit(game_over_score, font_pos_score)
        WIN.blit(continue_message, font_pos_continue)
        pygame.display.update()


# PÕHIMÄNG
def main():
    # Mängu taimer
    clock = pygame.time.Clock()

    # Uss algab keskel, suund paremale
    snake_pos = [180, 70]
    snake_body = [[200, 70], [190, 70], [180, 70]]  # Algsed kehaosad

    # Algne liikumissuund
    direction = 'right'
    # Skoor nullist
    score = 0
    # Vikerkaare režiim väljas
    rainbow_mode = False

    # Puuviljade olekumuutujad
    fruit_ate = False
    fruits = []
    fruit_limit = 1

    # Uss liigub algse kiirusega 1
    speed_multiplier = 1

    # Võimendi olek - kui aktiivne, tekib puuvilju rohkem
    powerup_active = False
    powerup_timer = 0
    POWERUP_DURATION = 8000  # 8 sekundit millisekundites
    POWERUP_FRUIT_BONUS = 3  # Lisatakse 3 puuvilja piirangule

    def aRainbowFruitExists(onScreenFruits):
        # Kontrollib kas vikerkaare puuvili on juba ekraanil
        for f in onScreenFruits:
            if f.getType() == 6:
                return True
        return False

    def aPowerupFruitExists(onScreenFruits):
        # Kontrollib kas võimendi puuvili on juba ekraanil
        for f in onScreenFruits:
            if f.getType() == 7:
                return True
        return False

    # MÄNGU PÕHITSÜKKEL
    while True:
        # Sündmuste töötlemine
        for event in pygame.event.get():
            # Mängu sulgemine
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            # Lülitame vikerkaare režiimi välja kui aeg on läbi
            if event.type == DISABLE_RAINBOW_MODE:
                rainbow_mode = False

        # Klahvide sisend liikumise jaoks
        keys = pygame.key.get_pressed()
        # Kontrollime suunda - ei lase vastassuunda minna
        if (keys[pygame.K_w] or keys[pygame.K_UP]) and direction != 'down':
            direction = 'up'
        if (keys[pygame.K_s] or keys[pygame.K_DOWN]) and direction != 'up':
            direction = 'down'
        if (keys[pygame.K_d] or keys[pygame.K_RIGHT]) and direction != 'left':
            direction = 'right'
        if (keys[pygame.K_a] or keys[pygame.K_LEFT]) and direction != 'right':
            direction = 'left'

        # Võimendi taimer - kontrollime kas aeg on läbi
        current_time = pygame.time.get_ticks()
        if powerup_active and current_time > powerup_timer:
            powerup_active = False  # Võimendi on lõppenud

        # Vikerkaare režiimi mõju muutujatele
        bg_col = BLACK
        score_mult = 1
        sc_col = WHITE
        rainbow_speed = 0

        # Vikerkaare režiimis muutub taust valgeks ja punktid kahekordistuvad
        if rainbow_mode:
            bg_col = WHITE
            sc_col = BLACK
            score_mult = RAINBOW_SCORE_MULT
            rainbow_speed = 5

        WIN.fill(bg_col)  # Täidame tausta

        # Joonistame ussi...
        if rainbow_mode:
            # Vikerkaare režiimis on uss mitmevärviline
            ind = len(snake_body) - 1
            rInd = 0
            while ind >= 0:
                pygame.draw.rect(WIN, RAINBOW[rInd], (snake_body[ind][0], snake_body[ind][1], 10, 10))
                ind -= 1
                rInd += 1
                if rInd == len(RAINBOW):
                    rInd = 0
        else:
            # Tavaliselt on uss roheline
            for square in snake_body:
                pygame.draw.rect(WIN, GREEN, (square[0], square[1], 10, 10))

        # Arvutame liikumiskiiruse
        speed = 10 * speed_multiplier + rainbow_speed

        # Liigutame ussi valitud suunas
        if direction == 'right':
            snake_pos[0] += speed
        elif direction == 'left':
            snake_pos[0] -= speed
        elif direction == 'up':
            snake_pos[1] -= speed
        elif direction == 'down':
            snake_pos[1] += speed

        # Lisame uue kehaosa ette
        snake_body.append(list(snake_pos))

        # Arvutame tegeliku puuviljapiiri (võimendiga või ilma)
        effective_fruit_limit = fruit_limit + (POWERUP_FRUIT_BONUS if powerup_active else 0)

        # Puuviljade genereerimine
        i = 0
        while i < effective_fruit_limit and len(fruits) < effective_fruit_limit:
            doChooseRandNum = True
            while doChooseRandNum:
                # Tüüp 7 on võimendi - valime harva (1 võimalus 8-st)
                rand_pool = list(range(1, UNIQUE_FRUIT_TYPES + 1))
                # Eemaldame liiga varajased või juba olemasolevad tüübid
                randNum = random.choice(rand_pool)
                doChooseRandNum = False

                # Kiiruse suurendamine liiga vara
                tooEarlyForSpeedInc = fruit_limit < 3 and randNum == 2
                # Uss on liiga lühike kahanemiseks
                snakeTooSmall = len(snake_body) <= 3 and randNum == 4
                # Vikerkaare puuvili ei tohi korduda
                tooMuchRainbow = (rainbow_mode or aRainbowFruitExists(fruits) or fruit_limit < 3) and randNum == 6
                # Võimendi ei tohi korduda ja tuleb harva
                tooMuchPowerup = (aPowerupFruitExists(fruits) or powerup_active or fruit_limit < 5) and randNum == 7

                if snakeTooSmall or tooMuchRainbow or tooEarlyForSpeedInc or tooMuchPowerup:
                    doChooseRandNum = True
            # Lõpp

            # Loome uue puuvilja juhuslikus kohas
            nFruit = Fruit([random.randrange(40, WIN_X - 40), random.randrange(40, WIN_Y - 40)], randNum)
            fruits.append(nFruit)
            i += 1

        # Puuviljade joonistamine JA efektid kokkupõrkel
        fruit_ate = False

        for f in fruits[:]:  # Kasutame koopiat et saaksime eemaldada
            f.draw()
            # Kontrollime kokkupõrget ussiga
            if pygame.Rect(snake_pos[0], snake_pos[1], 10, 10).colliderect(
                    pygame.Rect(f.pos[0], f.pos[1], 10, 10)):

                score += 5 * score_mult  # Põhipunktid
                fruits.remove(f)
                fruit_ate = True

                # Mängime punktide heli
                play_sound(SCORE_SOUND)

                # Rakendame puuvilja efekti vastavalt tüübile
                if f.fType == 1:
                    # Tüüp 1: Kahekordsed punktid
                    score += 5 * score_mult
                elif f.fType == 2:
                    # Tüüp 2: Kiiruse suurendamine
                    speed_multiplier += 0.05
                elif f.fType == 3:
                    # Tüüp 3: Kiiruse vähendamine
                    speed_multiplier -= 0.025
                elif f.fType == 4:
                    # Tüüp 4: Uss lüheneb
                    snake_body.pop(0)
                    snake_body.pop(0)
                elif f.fType == 5:
                    # Tüüp 5: Uss kasvab kiiremini
                    snake_body.append(list(snake_pos))
                elif f.fType == 6:
                    # Tüüp 6: Vikerkaare režiim sisse
                    rainbow_mode = True
                    pygame.time.set_timer(pygame.event.Event(DISABLE_RAINBOW_MODE), RAINBOW_TIME_DURATION, 1)
                elif f.fType == 7:
                    # Tüüp 7: VÕIMENDI - puuvilju tekib rohkem ajutiselt
                    powerup_active = True
                    powerup_timer = pygame.time.get_ticks() + POWERUP_DURATION
                    play_sound(POWERUP_SOUND)  # Eriline võimendi heli

        # Kui puuvilja ei söödud, eemaldame sabaotsast (liikumise simulatsioon)
        if fruit_ate == False:
            snake_body.pop(0)

        # Suurendame puuviljapiiri skoori põhjal
        if fruit_limit < MAX_FRUIT:
            fruit_limit = int(score / 50) + 1

        # Kuvame skoori ekraanil
        score_font = font.render(f'{score}', True, sc_col)
        font_pos = score_font.get_rect(center=(WIN_X // 2 - 40, 30))
        WIN.blit(score_font, font_pos)

        # Kui võimendi on aktiivne, kuvame indikaatori
        if powerup_active:
            remaining = max(0, (powerup_timer - pygame.time.get_ticks()) // 1000)
            powerup_text = sub_font.render(f'VÕIMENDI: {remaining}s', True, GOLD)
            WIN.blit(powerup_text, (10, 10))

        # Uuendame ekraani
        pygame.display.update()
        clock.tick(fps)

        # Kontrollime kokkupõrget oma kehaga (mäng läbi)
        for square in snake_body[:-3]:
            if pygame.Rect(square[0], square[1], 10, 10).colliderect(
                    pygame.Rect(snake_pos[0], snake_pos[1], 10, 10)):
                game_over(score)

        # Kontrollime piiridest väljumist (mäng läbi)
        pixel_nudge = 10
        if (snake_pos[0] + pixel_nudge <= 0 or snake_pos[0] >= WIN_X or
                snake_pos[1] + pixel_nudge <= 0 or snake_pos[1] >= WIN_Y):
            game_over(score)


# Käivitame mängu peamenüüst
main_menu()