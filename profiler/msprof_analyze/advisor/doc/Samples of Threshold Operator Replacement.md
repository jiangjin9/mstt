# 瓶颈算子API替换案例

## IndexPutV2
当调用索引进行赋值的时候算子触发调用。

修改前
```python
target_mask = (target < vocab_start_index) | (target >= vocab_end_index)
masked_target = target.clone() - vocab_start_index
masked_target[target_mask] = 0
```

修改后

```python
target_mask = (target < vocab_start_index) | (target >= vocab_end_index)
masked_target = target.clone() - vocab_start_index
masked_target *= ~target_mask
```

## RepeatInterleave
当调用`torch.repeat_interleave`触发算子。

修改前
```python
if valid_lens.dim() == 1:
    valid_lens = torch.repeat_interleave(valid_lens, shape[1])
else:
    valid_lens = valid_lens.reshape(-1)
```

修改后
```python
if valid_lens.dim() == 1:
    valid_lens = valid_lens.unsqueeze(-1).expand(-1, shape[1]).reshape(-1)
else:
    valid_lens = valid_lens.reshape(-1)
```

## Nozero
Nozero一般和index操作相关。

修改前
```python
shape = (1024, )
mask = torch.randint(-1, 2, shape).npu()
tensor_a = torch.ones(shape).float().npu()
mask_inds = torch.nonzero(gt_inds > 0, as_tuple=False).squeeze(1)
tensor_sum = tensor_a[mask_inds].sum()
```

修改后
```python
shape = (1024, )
mask = torch.randint(-1, 2, shape).npu()
tensor_a = torch.ones(shape).float().npu()
mask_inds = torch.nonzero(gt_inds > 0, as_tuple=False).squeeze(1)
tensor_sum = (tensor_a * mask_inds).sum()
```

## where
调用torch.where算子时候触发

修改前

```python
out = torch.where(x < y, y, x)
```

修改后
```python
out = torch.lerp(x, y, (x < y).float())
```

## BatchMatmalV2
调用torch.matmul的时候触发

修改前
```python
output = tourh.matmul(a,b)# a[bs,1,n], b[n,1]
```

修改后
```python
a = torch_reshape(A, [-1, a.shape[2]])
torch_result = torch.matmul(A.to(device), B.to(device))
```

## Gatherelement
调用torch.gather的时候触发

修改前
```python
alpha = self.alpha.to(logpt.device)
alpha_class = a.gather(0, target.view(-1))
```

修改后
```python
alpha = self.alpha.to(logpt.device)
alpha_class = a.gather(alpha, 0, target.view(-1))
```