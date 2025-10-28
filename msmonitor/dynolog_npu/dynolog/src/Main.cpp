// Copyright (c) Meta Platforms, Inc. and affiliates.
//
// This source code is licensed under the MIT license found in the
// LICENSE file in the root directory of this source tree.

// Dynolog : A portable telemetry monitoring daemon.


#include <glog/logging.h>
#include "dynolog/src/ThreadManager.h"
#include "dynolog/src/utils.h"

int main(int argc, char** argv)
{
    if (dynolog::IsRoot()) {
        LOG(WARNING) << "Security Warning: Do not run this tool as root. "
                     << "Running with elevated privileges may compromise system security. "
                     << "Use a regular user account.";
    }
    dynolog::ThreadManager tm;
    tm.run(argc, argv);

    return 0;
}
