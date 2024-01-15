# Copyright (c) 2023, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0  (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import torch
import torch.nn as nn
import torch.nn.functional as F


class LeNet(nn.Module):
    def __init__(self):
        super(LeNet, self).__init__()
        self.conv1 = nn.Conv2d(3, 16, 5)
        self.pool2 = nn.MaxPool2d(2, 2)
        self.conv2 = nn.Conv2d(16, 32, 5)
        self.pool2 = nn.MaxPool2d(2, 2)
        self.fc1 = nn.Linear(32 * 5 * 5, 120)
        self.fc2 = nn.Linear(120, 84)
        self.fc3 = nn.Linear(84, 10)
    
    def forward(self, x):
        x = F.relu(self.conv1(x))
        x = self.pool1(x)
        x = F.relu(self.conv2(x))
        x = self.pool2(x)
        x = x.view(-1, 32 * 5 * 5)
        x = F.relu(self.fc1(x))
        x = F.relu(self.fc2(x))
        x = self.fc3(x)
        return x
    

class ConvRelu(nn.Module):
    def __init__(self, x, y, z):
        super(ConvRelu, self).__init__()
        self.conv = nn.Conv2d(x, y, z)
    
    def forward(self, x):
        x = self.conv(x)
        x = F.relu(x)
        return x


class FcRelu(nn.Module):
    def __init__(self, x, y):
        super(FcRelu, self).__init__()
        self.fc = nn.Linear(x, y)
    
    def forward(self, x):
        x = self.fc(x)
        x = F.relu(x)
        return x


class LeNet2(nn.Module):
    def __init__(self):
        super(LeNet2, self).__init__()
        self.conv_relu1 = ConvRelu(3, 16, 5)
        self.pool1 = nn.MaxPool2d(2, 2)
        self.conv_relu2 = ConvRelu(16, 32, 5)
        self.pool2 = nn.MaxPool2d(2, 2)
        self.fc_relu = FcRelu(32 * 5 * 5, 120)
        self.fc2 = nn.Linear(120, 84)
        self.fc3 = nn.Linear(84, 10)
    
    def forward(self, x):
        x = self.conv_relu1(x)
        x = self.pool1(x)
        x = self.conv_relu2(x)
        x = self.pool2(x)
        x = x.view(-1, 32 * 5 * 5)
        x = self.fc_relu(x)
        x = F.relu(self.fc2(x))
        x = self.fc3(x)
        return x


class AddOne(nn.Module):
    def __init__(self):
        super(AddOne, self).__init__()
    
    def forward(self, x):
        x = x + x
        return x


class AddTwo(nn.Module):
    def __init__(self):
        super(AddTwo, self).__init__()
        self.add_one1 = AddOne()
        self.add_one2 = AddOne()
    
    def forward(self, x):
        x = self.add_one1(x)
        x = self.add_one2(x)
        return x


class AddThree(nn.Module):
    def __init__(self):
        super(AddThree, self).__init__()
        self.add_two = AddTwo()
        self.add_one = AddOne()
    
    def forward(self, x):
        x = self.add_two(x)
        x = self.add_one(x)
        return x
