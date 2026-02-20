import socket
import select
import keyboard
from functools import *
import json
import pygame
import Grid
from Player import Player

BLACK = (0, 0, 0)
RED = (178, 34, 34)
WHITE = (255, 255, 255)
X = 1000
Y = 650

SERVER_IP = '127.0.0.1'
SERVER_PORT = 12345
BUFFER_SIZE = 1024

CHARACTERS_DATA = [(2, 2, "pinkBot.png"), (2, 12, "blueBot.png"), (10, 2, "greenBot.png"), (10, 12, "orangeBot.png")]
KEYS_MAPPING = {pygame.K_UP: 'up', pygame.K_DOWN: 'down', pygame.K_LEFT: 'left', pygame.K_RIGHT: 'right',
                pygame.K_SPACE: 'space'}


def creating_window() -> None:
    surface = pygame.display.set_mode((X, Y))
    surface.fill(BLACK)
    pygame.display.set_caption("פוצץ אותה!")
    return None


def dict_to_grid(lst: list) -> None:
    for i in range(len(lst)):
        obj = lst[i]
        grid = Grid.Grid(pos_x=obj['x'], pos_y=obj['y'], colour=tuple(obj['colour'])
                         , is_object=obj['is_object'], is_poisoned=obj['is_poisoned']
                         , is_blowable=obj['is_blowable'])
        grid.set_image(obj['image'])
        grid.load_image()
        lst[i] = grid


def creating_matrix(lst: list) -> list[list]:
    matrix = []
    i = 0
    for _ in range(13):
        temp = []
        for _ in range(15):
            temp.append(lst[i])
            i += 1
        matrix.append(temp)
    return matrix


def creating_grid(lst: list) -> None:
    for square in lst:
        for grd in square:
            grd.square_drawing()
    return None


def object_on_screen(object, lst: list) -> None:
    screen = pygame.display.get_surface()
    square = lst[object.get_column()][object.get_row()]
    screen.blit(object.get_icon(), (square.get_pos_x() + 5, square.get_pos_y() + 1))
    return


def display_game_over_message(message: str) -> None:
    """הצג הודעת סוף משחק"""
    if not pygame.font.get_init():  # Check if it's already on
        pygame.font.init()
    screen = pygame.display.get_surface()
    font = pygame.font.Font(None, 60)
    text = font.render(message, True, RED)
    text_rect = text.get_rect(center=(X // 2, Y // 2))

    # רקע שחור מאחורי הטקסט
    background_rect = text_rect.inflate(40, 40)
    pygame.draw.rect(screen, BLACK, background_rect)
    pygame.draw.rect(screen, WHITE, background_rect, 3)

    screen.blit(text, text_rect)


# שינוי: הורדנו את server_addr מהפרמטרים, משתמשים רק בסוקט המחובר
def on_key_event(event, client_socket: socket.socket, state: dict, charcters: list) -> None:
    player = charcters[state['me']]
    message = ''
    if event.event_type == keyboard.KEY_DOWN:
        if event.name in ['up', 'down', 'left', 'right']:
            message = {
                "type": event.name
            }

            # Handle space with a tuple (e.g., coordinates or a command)
        elif event.name == 'space':
            # Example: Sending a tuple (x, y) or some specific data
            my_tuple = (player.get_column(), player.get_row())
            message = {
                "type": "space",
                "location": my_tuple
            }

        if message:
            try:
                # Convert dict to JSON string and encode to bytes
                json_data = json.dumps(message)
                client_socket.send((json_data + "\n").encode())
            except Exception as e:
                print(f"Error sending data: {e}")

        if event.name == 'esc':
            print("See you again later")
            keyboard.unhook_all()
            exit()


def player_movement(movement: str, bot: Player, grid_list: list) -> None:
    grid_list[bot.get_column()][bot.get_row()].square_drawing()
    if movement == "up":
        bot.up()
    if movement == "down":
        bot.down()
    if movement == "left":
        bot.left()
    if movement == "right":
        bot.right()


def update_all_players(id_to_socket:dict, active_players: list, characters: list,matrix: list) ->  None:
    for number in active_players:
        c, r, icon = CHARACTERS_DATA[number - 1]
        id_to_socket[number] = Player(column=c, row=r, icon=icon, grid_list=matrix)
        characters.append(id_to_socket[number])
    return None

def run_client():
    keyboard.unhook_all()  # Stop listening

    server_addr = (SERVER_IP, SERVER_PORT)

    # 1. יצירת סוקט TCP (SOCK_STREAM)
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    characters = []
    id_to_player = {1:None, 2:None, 3:None, 4:None}
    state = {"me": None}

    try:
        # 2. התחברות לשרת (Handshake)
        client_socket.connect(server_addr)
        print("Connected to server!")

        # 3. בקשת המפה - ב-TCP פשוט שולחים (send)
        request = {"type": "start_game"}
        client_socket.send((json.dumps(request) + "\n").encode())

        matrix = []

        # 4. קבלת נתונים (יכול להיות מידע גדול, לכן הגדלנו באפר)
        # הערה: ב-TCP לעיתים צריך לולאה כדי לקבל JSON מאוד גדול
        # data = client_socket.recv(65535).decode()
        #
        # grid_data = json.loads(data)
        # dict_to_grid(grid_data)
        # matrix = creating_matrix(grid_data)

        creating_window()
        creating_grid(matrix)
        pygame.display.flip()

        running = True
        inputs = [client_socket]
        # שינוי: partial מקבל רק את הסוקט
        # moving = partial(on_key_event, client_socket=client_socket, state=state, charcters=characters)
        # keyboard.hook(moving)

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                if state["me"] is not None and id_to_player[state["me"]].is_alive() and event.type == pygame.KEYDOWN:

                    if event.key in KEYS_MAPPING:
                        if event.key == pygame.K_SPACE:
                            p = id_to_player[state["me"]]
                            if len(p.get_active_bombs()) < p.get_max_bombs():
                                client_socket.send(
                                    (json.dumps({"type": KEYS_MAPPING[event.key], "location": (p.get_column(), p.get_row())}) + "\n").encode())
                        else:
                            client_socket.send(
                                (json.dumps({"type": KEYS_MAPPING[event.key]}) + "\n").encode())

                    elif event.key == pygame.K_ESCAPE:
                        print("See you again later")
                        keyboard.unhook_all()  # Stop listening
                        running = False
                        break

            # ה-Select מנטר גם את השרת (לחיבורים חדשים) וגם את הלקוחות (להודעות)
            readable, _, _ = select.select(inputs, [], [], 0.1)
            if readable:
                player_data = client_socket.recv(65535).decode()
                messages = player_data.split("\n")
                for message in messages:
                    if not message:
                        continue
                    player_data = json.loads(message)
                    if player_data.get("type") == "grid_list":
                        grid_data = json.loads(player_data["json"])
                        dict_to_grid(grid_data)
                        matrix = creating_matrix(grid_data)
                        creating_window()
                        creating_grid(matrix)
                        pygame.display.flip()

                    if "n" in player_data:
                        active = player_data["n"]
                        update_all_players(id_to_player, active, characters, matrix)
                        if "i" in player_data and state["me"] is None:
                            state["me"] = player_data["i"]


                    if "p" in player_data:
                        if "m" in player_data:
                            player = id_to_player[player_data["p"]]
                            movement = player_data["m"]
                            player_movement(movement, player, matrix)
                        if "b" in player_data:
                            player = id_to_player[player_data["p"]]
                            c, r = player_data["b"]
                            player.space(column=c, row=r)

                    if "disconnected" in player_data:
                        player_index = player_data["disconnected"]

                        bot = id_to_player[player_index]
                        # Redraw the empty square over the bot's old position
                        sqr = matrix[bot.get_column()][bot.get_row()]
                        sqr.square_drawing()
                        bot._is_alive = False

                        characters.remove(bot)
                        id_to_player[player_index] = None
                        # Ensure the index is valid before popping

            for p in characters:
                if p.is_alive():
                    p.was_poisoned()
                    object_on_screen(p, matrix)
                else:
                    if p is id_to_player[state["me"]]:
                        keyboard.unhook_all()
                        display_game_over_message("You lost!!")

            all_active_bombs = []
            for p in characters:
                active_bombs = p.get_active_bombs()
                all_active_bombs.extend(active_bombs)
            for bomb in all_active_bombs:
                object_on_screen(bomb, matrix)

            pygame.display.flip()






    except Exception as e:
        print(f"{e}")
        import traceback
        traceback.print_exc()
    finally:
        client_socket.close()
        print("Client closed.")


if __name__ == "__main__":
    run_client()
