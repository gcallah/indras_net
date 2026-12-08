import traceback
from enum import Enum, auto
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


def listenForMessages(conn, model):
    """
        The process then goes into an infinite loop listening on the pipe
    """
    while True:
        try:
            message = conn.recv()
        except EOFError:  # the server closed its end: we are done
            return
        try:
            handle_message(conn, model, message)
        except Exception:
            conn.send(ModelError(traceback.format_exc()))


"""
    Each process spawned holds the model
    The process then waits on the parent process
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
    """
        The first time a process is created,
        send it back through the pipe
    """
    conn.send(model)
    listenForMessages(conn, model)


def createNewModel(conn, model_name):
    try:
        model = mdl.Model(model_name, grp_struct={}, props={})
    except Exception:
        conn.send(ModelError(traceback.format_exc()))
        return
    conn.send(model)
    listenForMessages(conn, model)
