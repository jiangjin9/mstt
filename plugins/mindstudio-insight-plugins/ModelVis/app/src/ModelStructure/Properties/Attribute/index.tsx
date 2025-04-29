// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//
// Licensed under the Apache License, Version 2.0  (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
// http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

import StringLike from "./StringLike"
import StringLikeArray from "./StringLikeArray"
import TensorVals from "./TensorVals"
import TensorsTuple from "./TensorsTuple"

type Props = {
  name: string
  attr: AttrValue
}

const Attribute = ({ name, attr }: Props) => {
  const { type, value } = attr

  switch (type) {
    case "string-like":
    case "tensor-val":
      return <StringLike name={name} value={value}/>
    case "string-like-array":
      return <StringLikeArray name={name} value={value}/>
    case "tensor-vals":
      return <TensorVals name={name} value={value}/>
    case "tensors-tuple":
      return <TensorsTuple name={name} value={value}/>
    default:
      break
  }
}

export default Attribute
