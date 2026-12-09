from lru import LRU
import os
from multiprocessing import Process, Pipe, cpu_count
from multiprocessing.connection import Client
import werkzeug.exceptions as wz
from APIServer.model_process import (createModelProcess,
                                     Message,
                                     ModelError,
                                     CommunicationType,
                                     createNewModel,
                                     socket_path)
from db.model_db import get_model_by_id

TEST_MODEL_ID = 0


class ModelProcessAttrs:

    """
        New model is being created, once the endpoint is done
        we call spawn_model within ModelManager
    """
    def __init__(self, process, parent_conn, model_id):
        self.process = process
        self.parent_conn = parent_conn
        self.model_id = model_id


class ModelManager:

    def __init__(self):
        print("Creating new model manager")
        """
            Max number of process to run at parallel
            Can be used to check before caching a process
        """
        self.maxSize = cpu_count() * 5 + 1
        self.processes = LRU(self.maxSize)
        self.spawn_model(isTest=True)

    def terminate_model(self, exec_key=None):
        """
        Stop a model. We may not have made it (another server process
        may have), so ask it to stop; if it is our child, also reap it.
        """
        if exec_key is None:
            (exec_key, _) = self.processes.peek_last_item()
        try:
            self.request(exec_key, Message(CommunicationType.STOP))
        except (wz.NotFound, wz.InternalServerError):
            pass
        if exec_key in self.processes:
            process = self.processes[exec_key].process
            del self.processes[exec_key]
            process.join(timeout=1)
            if process.is_alive():
                process.terminate()
                process.join()
            process.close()

    """
        First step to occur after model is initialized
        When we start the server we don't have
        child processes until we get requests
        model_id is used as a username for that model to identify it
    """
    def spawn_model(self, model_id=None, payload=None, model_name=None,
                    isTest=False):
        if (len(self.processes.items()) == self.maxSize):
            self.terminate_model()
        """
            We use pipe to communicate between parent and child
            Child process runs the actual model
        """
        parent_conn, child_conn = Pipe()
        # Each model runs in its own process
        if model_name is None:
            new_process = Process(target=createModelProcess,
                                  args=(child_conn, model_id, payload, isTest))
        else:
            new_process = Process(target=createNewModel,
                                  args=(child_conn, model_name))
        # Daemon processes end with the server, instead of keeping it from
        # exiting.
        new_process.daemon = True
        mp = ModelProcessAttrs(new_process, parent_conn,
                               model_id if not isTest else TEST_MODEL_ID)
        new_process.start()
        # Close our copy of the child's end, so that if the child dies
        # recv() raises EOFError instead of waiting forever.
        child_conn.close()
        try:
            model = self.receive(parent_conn)
        except wz.InternalServerError:
            new_process.join(timeout=1)
            if new_process.is_alive():
                new_process.terminate()
            raise
        if not hasattr(model, 'exec_key'):  # e.g. an error dict
            new_process.terminate()
            raise wz.NotFound(str(model))
        parent_conn.close()  # from now on we talk over the model's socket
        self.processes[model.exec_key] = mp
        return model

    def receive(self, conn, exec_key=None):
        """
        Get a result from a model process. If the model raised an error
        or its process died, report it as a 500 instead of hanging.
        """
        try:
            result = conn.recv()
        except EOFError:
            if exec_key is not None and exec_key in self.processes:
                del self.processes[exec_key]
            result = ModelError("ProcessError: the model process exited.")
        if isinstance(result, ModelError):
            print(result.details)
            raise wz.InternalServerError(
                f"The model failed: {result.summary()}")
        return result

    def request(self, exec_key, message):
        """
        Send `message` to the model for `exec_key`, wherever it runs, and
        return its answer.
        """
        path = socket_path(exec_key)
        try:
            conn = Client(path, family="AF_UNIX")
        except (FileNotFoundError, ConnectionRefusedError):
            if os.path.exists(path):  # its process is gone
                os.unlink(path)
            raise wz.NotFound(f"Model Key: {exec_key}, not found.")
        with conn:
            conn.send(message)
            return self.receive(conn, exec_key)

    def run_model(self, exec_key, runtime):
        return self.request(exec_key, Message(CommunicationType.RUN_MODEL,
                                              {'runtime': runtime}))

    def get_model(self, exec_key):
        return self.request(exec_key, Message(CommunicationType.GET_MODEL))

    def get_agent(self, exec_key, agent_name):
        return self.request(exec_key,
                            Message(CommunicationType.AGENT_INFO,
                                    {'agent_name': agent_name}))

    def create_group(self, exec_key, jrep, group_color,
                     group_num_of_members, group_name):
        return self.request(exec_key,
                            Message(CommunicationType.CREATE_GROUP,
                                    {'jrep': jrep,
                                     'group_color': group_color,
                                     'group_num_of_members':
                                         group_num_of_members,
                                     'group_name': group_name}))

    def to_json(self):
        ret_json = {}
        for key, val in self.processes.items():
            ret_json[key] = get_model_by_id(val.model_id).name
        return ret_json

    def exit(self):
        for key in list(self.processes.keys()):
            self.terminate_model(key)


modelManager = ModelManager()
