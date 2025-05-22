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

const TensorsTuple = ({ name, value }: AttrProps<"tensors-tuple">) => <div
  className="flex justify-between">
  <div className="w-24">
    {name}
  </div>

  <div className="flex flex-1 flex-col">
    {value.map((tensors, i) =>
      <div key={i} className="flex pl-2">
        <div className="font-medium text-gray-400">
          -
        </div>

        {tensors.map((tensor, j) =>
          <div key={j} className="ml-2 flex">
            <div className="mr-1 h-1 w-1 self-center rounded-full bg-gray-500"/>
            <div>
              {tensor}
            </div>
          </div>)}
      </div>)}
  </div>
</div>

export default TensorsTuple
