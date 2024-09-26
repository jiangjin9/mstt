# TorchAir训练场景Dump案例

## GE开启融合（默认）dump

```python
import os
import numpy as np
import torch, torch_npu, torchvision
import torchair as tng
from msit_llm.dump import torchair_dump
import torch.optim as optim

target_dtype = torch.float16
model = torchvision.models.resnet50(pretrained=True).eval().to(target_dtype).npu()
if not os.path.exists('aa_224_224.npy'):
    np.save('aa_224_224.npy', np.random.uniform(size=[1, 3, 224, 224]))
aa = torch.from_numpy(np.load('aa_224_224.npy')).to(target_dtype).npu()

config = torchair_dump.get_ge_dump_config(dump_path="dump_gefusion_open_train")
npu_backend = tng.get_npu_backend(compiler_config=config)
model = torch.compile(model, backend=npu_backend)

criterion = torch.nn.CrossEntropyLoss()
optimizer = optim.SGD(model.parameters(), lr=0.01, momentum=0.9)

if not os.path.exists('bb_1.pt'):
    torch.save(torch.randint(0, 1000, (1,), dtype=torch.long), 'bb_1.pt')
bb = torch.load('bb_1.pt').npu()

optimizer.zero_grad()
output = model(aa)
loss = criterion(output, bb)
print(loss)
print("loss finished")
loss.backward()
print("backward finished")
optimizer.step()
print(f"loss gradient: {loss.grad}")
```

## FX dump

```python
import os
import numpy as np
import torch, torch_npu, torchvision
import torchair as tng
from msit_llm.dump import torchair_dump
import torch.optim as optim

target_dtype = torch.float16
model = torchvision.models.resnet50(pretrained=True).eval().to(target_dtype).npu()
if not os.path.exists('../aa_224_224.npy'):
    np.save('../aa_224_224.npy', np.random.uniform(size=[1, 3, 224, 224]))
aa = torch.from_numpy(np.load('../aa_224_224.npy')).to(target_dtype).npu()

config = torchair_dump.get_fx_dump_config()
npu_backend = tng.get_npu_backend(compiler_config=config)
model = torch.compile(model, backend=npu_backend)

criterion = torch.nn.CrossEntropyLoss()
optimizer = optim.SGD(model.parameters(), lr=0.01, momentum=0.9)

if not os.path.exists('../bb_1.pt'):
    torch.save(torch.randint(0, 1000, (1,), dtype=torch.long), '../bb_1.pt')
bb = torch.load('../bb_1.pt').npu()

optimizer.zero_grad()
output = model(aa)
loss = criterion(output, bb)
print(loss)
print("loss finished")
loss.backward()
print("backward finished")
optimizer.step()
print(f"loss gradient: {loss.grad}")
```

## GE关闭融合模式dump

```python
import os
import numpy as np
import torch, torch_npu, torchvision
import torchair as tng
from msit_llm.dump import torchair_dump
import torch.optim as optim

target_dtype = torch.float16
model = torchvision.models.resnet50(pretrained=True).eval().to(target_dtype).npu()
if not os.path.exists('aa_224_224.npy'):
    np.save('aa_224_224.npy', np.random.uniform(size=[1, 3, 224, 224]))
aa = torch.from_numpy(np.load('aa_224_224.npy')).to(target_dtype).npu()

config = torchair_dump.get_ge_dump_config(dump_path="dump_gefusion_close_train", fusion_switch_file='./fusion_switch.json')
npu_backend = tng.get_npu_backend(compiler_config=config)
model = torch.compile(model, backend=npu_backend)

criterion = torch.nn.CrossEntropyLoss()
optimizer = optim.SGD(model.parameters(), lr=0.01, momentum=0.9)

if not os.path.exists('bb_1.pt'):
    torch.save(torch.randint(0, 1000, (1,), dtype=torch.long), 'bb_1.pt')
bb = torch.load('bb_1.pt').npu()

optimizer.zero_grad()
output = model(aa)
loss = criterion(output, bb)
print(loss)
print("loss finished")
loss.backward()
print("backward finished")
optimizer.step()
print(f"loss gradient: {loss.grad}")
```

新建fusion_switch.json文件，内容如下：

```json
{
  "Switch": {
    "GraphFusion": {
      "ALL": "off"
    },
    "UBFusion": {
      "ALL": "off"
    }
  }
}
```

