import yaml

class Config:
    def __init__(self, dump_path=None, jit_compile=None, compile_option=None, comparison_algorithm=None, real_data=None):
        self.dump_path = dump_path
        self.jit_compile = jit_compile
        self.compile_option = compile_option
        self.comparison_algorithm = comparison_algorithm
        self.real_data = real_data

    def read_yaml(self, file_path, user_input=None):
        if user_input:
            self.dump_path = user_input.get('dump_path', self.dump_path)
            self.jit_compile = user_input.get('jit_compile', self.jit_compile)
            self.compile_option = user_input.get('compile_option', self.compile_option)
            self.comparison_algorithm = user_input.get('comparison_algorithm', self.comparison_algorithm)
            self.real_data = user_input.get('real_data', self.real_data)

        else:
            with open(file_path, 'r') as file:
                data = yaml.safe_load(file)
                self.dump_path = data.get('dump_path', self.dump_path)
                self.jit_compile = data.get('jit_compile', self.jit_compile)
                self.compile_option = data.get('compile_option', self.compile_option)
                self.comparison_algorithm = data.get('comparison_algorithm', self.comparison_algorithm)
                self.real_data = data.get('real_data', self.real_data)