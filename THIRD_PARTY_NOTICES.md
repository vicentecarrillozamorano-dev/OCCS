# Third-party notices

occs is distributed under the GNU General Public License v3.0 (see LICENSE).
The parts listed below derive from IDAES-PSE and keep its BSD-3-Clause notice,
which is compatible with the GPL.

```
THIRD-PARTY NOTICE: IDAES-PSE
================================================================================

Two parts of this repository derive from IDAES-PSE, and are distributed under
its licence, reproduced below:

  * the scaling helpers `_scale_liquid` / `_scale_vapor` in
    validation/reference/idaes_oracle.py, adapted from the IDAES test suite;
  * the coefficients and functional form of the N2O-analogy Henry's constant
    for aqueous MEA (Jiru et al. 2012) in src/occs/data/mea_chemistry.json,
    key physical_solubility_n2o_analogy.mea_solution, and its evaluation in
    src/occs/properties/mea_speciation.py (henry_co2_solution), taken from
    idaes.models_extra.column_models.properties.MEA_solvent.N2OAnalogy.

Everything else in validation/ uses IDAES only through its public API. The
occs package itself never imports IDAES.

--------------------------------------------------------------------------------
License
=======

Institute for the Design of Advanced Energy Systems Process Systems Engineering
Framework (IDAES PSE Framework) Copyright (c) 2018-2026, by the software owners: The
Regents of the University of California, through Lawrence Berkeley National
Laboratory,  National Technology & Engineering Solutions of Sandia, LLC,
Carnegie Mellon University, West Virginia University Research Corporation, et al.
All rights reserved.

Redistribution and use in source and binary forms, with or without modification,
are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
this list of conditions and the following disclaimer in the documentation and/or
other materials provided with the distribution.

3. Neither the name of the Institute for the Design of Advanced Energy Systems
(IDAES), University of California, Lawrence Berkeley National Laboratory,
National Technology & Engineering Solutions of Sandia, LLC, Sandia National
Laboratories, Carnegie Mellon University, West Virginia University Research
Corporation, U.S. Dept. of Energy, nor the names of its contributors may be used
to endorse or promote products derived from this software without specific
prior written permission.


THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT OWNER OR CONTRIBUTORS BE LIABLE FOR
ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES
(INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON
ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

You are under no obligation whatsoever to provide any bug fixes, patches, or
upgrades to the features, functionality or performance of the source code
("Enhancements") to anyone; however, if you choose to make your Enhancements
available either publicly, or directly to Lawrence Berkeley National Laboratory,
without imposing a separate written license agreement for such Enhancements,
then you hereby grant Lawrence Berkeley National Laboratory the following
license: a  non-exclusive, royalty-free perpetual license to install, use,
modify, prepare derivative works, incorporate into other computer software,
distribute, and sublicense such enhancements or derivative works thereof, in
binary and source code form.
```
