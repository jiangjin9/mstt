class ModuleProcesser:
    module_stack = []
    api_parent_node = ""
    module_node = {}
    current_module_name = ""

    def node_hook(self, name, **kwargs):
        name_template = name
        prefix = name_template.rsplit("_", 2)[0]

        def pre_hook(module, input, output=None):
            if self.module_stack:
                ModuleProcesser.module_node[prefix] = self.module_stack[-1]
            else:
                ModuleProcesser.module_node[prefix] = None

            ModuleProcesser.module_stack.append(prefix)
            if self.module_stack:
                ModuleProcesser.api_parent_node = self.module_stack[-1]

        def end_hook(module, input, output=None):
            if self.module_stack:
                ModuleProcesser.module_stack.pop()
            if self.module_stack:
                ModuleProcesser.api_parent_node = self.module_stack[-1]
            else:
                ModuleProcesser.api_parent_node = None

        if "start" in name:
            return pre_hook
        else:
            return end_hook
