import os
import threading
import time
import traceback
from enum import Enum, auto
from multiprocessing.connection import Listener
from APIServer.model_api import create_model
import lib.model as mdl
import lib.agent as agt
from model_generator.model_generator import create_group

import models.basic as bsc


# All the function that can be run on a model to get info must be defined here
class CommunicationType(Enum):
    RUN_MODEL = auto()
    AGENT_INFO = auto()
    GET_MODEL = auto()
    CREATE_GROUP = auto()
    STOP = auto()


# Each model process listens on a Unix socket named for its exec key, so
# that any server process can reach it: a production server runs several
# worker processes, and the one that made a model may not get the next
# request for it. The directory is private to the user running the server.
SOCKET_DIR = os.environ.get(
    "INDRA_SOCKET_DIR",
    os.path.join("/tmp" if os.path.isdir("/tmp") else os.getcwd(),
                 f"indra_models-{os.getuid()}"))
# A model nobody has asked about for this many seconds shuts itself down:
IDLE_SECS = int(os.environ.get("INDRA_MODEL_IDLE_SECS", 60 * 60))


def socket_path(exec_key):
    return os.path.join(SOCKET_DIR, f"{exec_key}.sock")


class Message:
    def __init__(self, communication_type, data=None):
        self.type = communication_type
        self.data = data


class ModelError:
    """
    Sent back through the pipe in place of a result when the model
    raises an exception, so the server can report it instead of waiting.
    """
    def __init__(self, details):
        self.details = details

    def summary(self):
        """
        The last line of the traceback, e.g. "ValueError: bad value".
        """
        return self.details.strip().splitlines()[-1]


def handle_message(conn, model, message):
    if message.type == CommunicationType.RUN_MODEL:
        periods = message.data['runtime']
        model.runN(int(periods))
        conn.send(model)
    elif message.type == CommunicationType.GET_MODEL:
        conn.send(model)
    elif message.type == CommunicationType.AGENT_INFO:
        agent = model.get_agent(message.data['agent_name'])
        conn.send(agent)
    elif message.type == CommunicationType.CREATE_GROUP:
        new_group = create_group(message.data['jrep'],
                                 message.data['group_color'],
                                 message.data['group_num_of_members'],
                                 message.data['group_name'])
        agt.join(model.env, new_group[0])
        conn.send(model)


def open_listener(exec_key):
    """
    Listen for requests about this model. A stale socket file left by a
    model that died, or by an earlier test model, is replaced.
    """
    os.makedirs(SOCKET_DIR, mode=0o700, exist_ok=True)
    path = socket_path(exec_key)
    if os.path.exists(path):
        os.unlink(path)
    return Listener(path, family="AF_UNIX")


def shut_down(path):
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass
    os._exit(0)


def watch_for_idleness(path, last_used):
    while True:
        time.sleep(min(IDLE_SECS, 60))
        if time.monotonic() - last_used[0] > IDLE_SECS:
            shut_down(path)


def listenForMessages(listener, model):
    """
    Serve requests about our model, one connection at a time, until we
    are told to stop or sit idle too long.
    """
    path = listener.address
    last_used = [time.monotonic()]
    threading.Thread(target=watch_for_idleness, args=(path, last_used),
                     daemon=True).start()
    while True:
        with listener.accept() as conn:
            while True:
                try:
                    message = conn.recv()
                except EOFError:  # the server is done with this request
                    break
                last_used[0] = time.monotonic()
                if message.type == CommunicationType.STOP:
                    conn.send(True)
                    shut_down(path)
                try:
                    handle_message(conn, model, message)
                except Exception:
                    conn.send(ModelError(traceback.format_exc()))


def start_serving(conn, model):
    """
    Open our socket, then hand the new model back through the pipe it was
    made over (so no request can arrive before we listen), and serve.
    """
    if not hasattr(model, "exec_key"):  # e.g. an error dict: no model
        conn.send(model)
        return
    try:
        listener = open_listener(model.exec_key)
    except Exception:
        conn.send(ModelError(traceback.format_exc()))
        return
    conn.send(model)
    conn.close()
    listenForMessages(listener, model)


"""
    Each process spawned holds the model
    The process then waits for the server
    to send messages with a communication type
    and responds correspondingly
"""


def createModelProcess(conn, model_id, payload, is_test):
    try:
        if (is_test):
            model = bsc.create_model(create_for_test=True)
        else:
            model = create_model(model_id, payload)
    except Exception:
        conn.send(ModelError(traceback.format_exc()))
        return
    start_serving(conn, model)


def createNewModel(conn, model_name):
    try:
        model = mdl.Model(model_name, grp_struct={}, props={})
    except Exception:
        conn.send(ModelError(traceback.format_exc()))
        return
    start_serving(conn, model)
