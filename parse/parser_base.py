from sir.function import Function
from sir.basicblock import BasicBlock
from sir.instruction import Instruction
from sir.controlcode import ControlCode
from sir.defuse import DefUse
from sir.operand import Operand
from sir.operand import InvalidOperandException

class NoParsingEffort(Exception):
    pass

class UnmatchedControlCode(Exception):
    pass

REG_PREFIX = 'R'
ARG_PREFIX = 'c[0x0]'
ARG_OFFSET = 320 # 0x140
THREAD_IDX = 'SR_TID'

PTRREG_PREFIX = '[R'
PATH_PREFIX = 'P'
PTR_PREFIX = '['
PTR_SUFFIX = ']'

class SaSSParserBase:
    def __init__(self, isa, file):
        self.file = file

    # Parse the SaSS text file
    def apply(self):
        # List of functions
        Funcs = []

        # The current function that is under parsing
        CurrFunc = None

        # The instruction list
        Insts = []

        # Remove curly braces from dual issue
        lines = self.file.split('\n')
        modified_lines = []
        skip_next = False
        for i, line in enumerate(lines):
            if skip_next:
                skip_next = False
                continue
            if '{' in line:
                line = line.replace("{", "")
            if "}" in line:
                if line[-1] != "/":
                    line = line + lines[i + 1]
                    line = line.replace("\n", "")
                    skip_next = True
                line = line.replace("}",";")
            modified_lines.append(line)

        lines = modified_lines

        # Main loop that parse the SaSS text file
        for line_num, line in enumerate(lines):
            # Process lines in SaSS text file

            # Process function title and misc
            PrevFunc = CurrFunc
            CurrFunc = self.CreateFunction(line, PrevFunc, Insts)
            if PrevFunc != CurrFunc and CurrFunc != None:
                # Just create a new functino
                if PrevFunc != None:
                    # Add the parsed function
                    Funcs.append(PrevFunc)
                    # Clean the instruction list
                    Insts = []
                    
                continue
            else:
                CurrFunc = PrevFunc
                
            # Process function body
            self.ParseFuncBody(line, Insts, CurrFunc)

        # Process the last function
        if CurrFunc != None:
            # Create def-use chain
            CurrFunc.DefUse = self.CreateDefUse(Insts)
            
            # Wrap up previous function by creating control-flow graph
            CurrFunc.blocks = self.CreateCFG(self.SplitBlocks(Insts))

            # Add the parsed function
            Funcs.append(CurrFunc)
            
        return Funcs

    # Parse the file line to create new function
    def CreateFunction(self, line, PrevFunc, Insts):
        if (not ("/*" in line and "*/" in line)):
            # Check function start
            if ("Function : " in line):
                # Wrap up previous function by creating control-flow graph
                if PrevFunc != None:
                    CurrFunc.blocks = self.CreateCFG(self.SplitBlocks(Insts))
                    
                # Check the function name
                items = line.split(' : ')

                # Create new function
                return Function(items[1])

        return None

    # Parse the function body from file lines
    def ParseFuncBody(self, line, Insts):
        raise NoParsingEffort

    def GetMainOpcode(self, Inst):
        Idx = 0
        if Inst.IsPredicateReg(Inst._opcodes[0]):
            Idx = 1
        if Idx < len(Inst._opcodes):
            return Inst._opcodes[Idx]
        return None

    def IsBRAInst(self, Inst):
        return self.GetMainOpcode(Inst) == "BRA"

    def GetBRATarget(self, Inst):
        Parts = Inst._InstContent.split()
        for i, Part in enumerate(Parts):
            if Part == "BRA" and i + 1 < len(Parts):
                TargetStr = Parts[i + 1].strip(';').strip()
                try:
                    return int(TargetStr, 16)
                except ValueError:
                    return 0
        return 0

    def FindBlockAtAddr(self, TargetAddr, AllBlocks):
        BestBB = None
        BestAddr = None
        for BB in AllBlocks:
            if BB.addr_content is None:
                continue
            if BB.addr >= TargetAddr:
                if BestBB is None or BB.addr < BestAddr:
                    BestBB = BB
                    BestAddr = BB.addr
        return BestBB

    def AddBRATargetEdges(self, AllBlocks):
        for BB in AllBlocks:
            for Inst in BB.instructions:
                if self.IsBRAInst(Inst):
                    Target = self.GetBRATarget(Inst)
                    if Target == 0:
                        continue
                    TargetBB = self.FindBlockAtAddr(Target, AllBlocks)
                    if TargetBB is not None:
                        BB.AddSucc(TargetBB)
                        TargetBB.AddPred(BB)

    def CollectBRATargets(self, Insts):
        InstAddrs = sorted(set(int(Inst.id, 16) for Inst in Insts))
        Targets = set()
        for Inst in Insts:
            if self.IsBRAInst(Inst):
                RawTarget = self.GetBRATarget(Inst)
                if RawTarget == 0:
                    continue
                Resolved = None
                for Addr in InstAddrs:
                    if Addr >= RawTarget:
                        Resolved = Addr
                        break
                if Resolved is not None:
                    Targets.add(Resolved)
        return Targets

    # Split basic block from the list of instructions and build CFG edges
    def SplitBlocks(self, Insts):
        BRATargets = self.CollectBRATargets(Insts)

        leaders = set()
        if Insts:
            leaders.add(0)

        prev_pflag_str = None
        for i, Inst in enumerate(Insts):
            InstAddr = int(Inst.id, 16)

            if InstAddr in BRATargets:
                leaders.add(i)

            if self.IsBRAInst(Inst) or Inst.IsExit():
                if i + 1 < len(Insts):
                    leaders.add(i + 1)

            pflag_str = str(Inst.pflag)
            if pflag_str != str(prev_pflag_str):
                leaders.add(i)
            prev_pflag_str = pflag_str

        BBs = []
        sorted_leaders = sorted(leaders)
        for li in range(len(sorted_leaders)):
            start = sorted_leaders[li]
            end = sorted_leaders[li + 1] if li + 1 < len(sorted_leaders) else len(Insts)
            if start >= len(Insts):
                continue
            block_insts = Insts[start:end]
            if not block_insts:
                continue

            PFlag = block_insts[0].pflag
            BB = BasicBlock(block_insts[0].id, PFlag)
            for Inst in block_insts:
                BB.AppendInst(Inst)
            BBs.append(BB)

        for i in range(len(BBs)):
            BB = BBs[i]
            LastInst = BB.instructions[-1]
            NextBB = BBs[i + 1] if i + 1 < len(BBs) else None

            if self.IsBRAInst(LastInst):
                TargetAddr = self.GetBRATarget(LastInst)
                if TargetAddr > 0:
                    TargetBB = self.FindBlockAtAddr(TargetAddr, BBs)
                    if TargetBB is not None:
                        BB.AddSucc(TargetBB)
                        TargetBB.AddPred(BB)
                continue

            if LastInst.IsExit():
                continue

            if NextBB is None:
                continue

            if BB._PFlag is not None:
                BB.AddSucc(NextBB)
                NextBB.AddPred(BB)
            else:
                if NextBB._PFlag is None:
                    BB.AddSucc(NextBB)
                    NextBB.AddPred(BB)
                else:
                    j = i + 1
                    while j < len(BBs) and BBs[j]._PFlag is not None:
                        BB.AddSucc(BBs[j])
                        BBs[j].AddPred(BB)
                        j += 1
                    if j < len(BBs):
                        BB.AddSucc(BBs[j])
                        BBs[j].AddPred(BB)

        for i in range(len(BBs)):
            BB = BBs[i]
            if BB._PFlag is None:
                continue
            LastInst = BB.instructions[-1]
            if self.IsBRAInst(LastInst) or LastInst.IsExit():
                continue
            j = i + 1
            while j < len(BBs) and BBs[j]._PFlag is not None:
                j += 1
            if j < len(BBs):
                BB.AddSucc(BBs[j])
                BBs[j].AddPred(BB)

        return BBs

    # Retrieve instruction ID
    def GetInstNum(self, line):
        items = line.split('/*')
        return items[1]
    
    def ExtractPredicateReg(self, opcode):
        if opcode[0] == '@' and opcode[1] == 'P' and opcode[2].isdigit():
            return opcode[1:3]
        
        return None
    
    def ExtractPredicateRegNeg(self, opcode):
        if opcode[0] == '@' and opcode[1] == '!' and opcode[2] == 'P' and opcode[3].isdigit():
            return opcode[1:4]
            
        return None
    
    # Retrieve instruction's opcode
    def GetInstOpcode(self, line):
        items = line.split(';')
        line = (items[0].lstrip())
        items = line.split(' ')
        # Get opcode
        opcode = items[0]
        PFlag = None
        # Handle the condntion branch flags
        # if opcode == "@P0":
        #     PFlag = "P0"
        #     opcode = items[1]
        # elif opcode == "@!P0":
        #     PFlag = "!P0"
        #     opcode = items[1]
        pred_reg = self.ExtractPredicateReg(opcode)
        pred_reg_neg = self.ExtractPredicateRegNeg(opcode)
        rest_content = line.replace(items[0], "")
        if pred_reg:
            PFlag = pred_reg 
            opcode = items[1]
            rest_content = rest_content.replace(items[1], "")
        elif pred_reg_neg:
            PFlag = pred_reg_neg
            opcode = items[1]
            rest_content = rest_content.replace(items[1], "")
            
        return opcode, PFlag, rest_content

    # Retrieve instruction's operands
    def GetInstOperands(self, line):
        items = line.split(',')
        ops = []
        for item in items:
            operand = item.lstrip()
            if (operand != ''):
                ops.append(operand)

        return ops 

    # Parse instruction, includes operators and operands
    def ParseInstruction(self, InstID, Opcode_Content, PFlag, Operands_Content, Operands_Detail, CurrFunc):
        # Parse opcodes
        Opcodes = Opcode_Content.split('.')
        if PFlag != None:
            Opcodes.insert(0, PFlag)

        # Parse operands
        Operands = []
        for Operand_Content in Operands_Content:
            Operands.append(self.ParseOperand(Operand_Content, CurrFunc))

        # Create instruction
        return Instruction(InstID, Opcodes, Operands, Opcode_Content + " " + Operands_Detail)

    # Parse operand
    def ParseOperand(self, Operand_Content, CurrFunc):
        Operand_Content = Operand_Content.lstrip()
        IsReg = False
        Reg = None
        Name = None
        Suffix = None
        ArgOffset = -1
        IsArg = False
        IsDim = False
        IsThreadIdx = False

        # Check if it is a register for address pointer, e.g. [R0]
        if Operand_Content.find(PTRREG_PREFIX) == 0: # operand starts from '[R'
            # Fill out the ptr related charactors
            Operand_Content = Operand_Content.replace(PTR_PREFIX, "")
            Operand_Content = Operand_Content.replace(PTR_SUFFIX, "")
            
        # Check if it is a register
        if Operand_Content.find(REG_PREFIX) == 0: # operand starts from 'R' 
            IsReg = True
            Reg = Operand_Content
            Name = Operand_Content
            
            # Get the suffix of given operand
            items = Operand_Content.split('.')
            if len(items) > 1:
                Reg = items[0]
                Suffix = items[1]
                if len(items) > 2 and items[2] != "reuse": # reuse is a assembly hint for register reuse
                        raise InvalidOperandException
                
            return Operand(Name, Reg, Suffix, ArgOffset, IsReg, IsArg, IsDim, IsThreadIdx)

        # Check if it is a jump flag
        if Operand_Content.find(PATH_PREFIX) == 0: # operand starts from 'P'
            IsReg = True
            Reg = Operand_Content
            Name = Operand_Content

            return Operand(Name, Reg, Suffix, ArgOffset, IsReg, IsArg, IsDim, IsThreadIdx)
        
        # Check if it is a function argument or dimension related value
        if Operand_Content.find(ARG_PREFIX) == 0: 
            IsArg = True

            # Get the suffix of given operand
            items = Operand_Content.split('.')
            if len(items) > 1:
                Suffix = items[1]
                if len(items) > 2:
                    raise InvalidOperandException

                Operand_Content = items[0]
        
            ArgOffset = self.GetArgOffset(Operand_Content.replace(ARG_PREFIX, ""))
            if ArgOffset < ARG_OFFSET:
                IsArg = False
                IsDim = True

            # Create argument operaand
            Arg = Operand(Name, Reg, Suffix, ArgOffset, IsReg, IsArg, IsDim, IsThreadIdx)

            # Register argument to function
            CurrFunc.RegisterArg(ArgOffset, Arg)

            return Arg
        
        # Check if it is a special value
        items = Operand_Content.split('.')
        if len(items) == 2:
            if items[0].find(THREAD_IDX) == 0:                
                IsThreadIdx = True
                Suffix = items[1]

        return Operand(Name, Reg, Suffix, ArgOffset, IsReg, IsArg, IsDim, IsThreadIdx)

    # Parse the argument offset
    def GetArgOffset(self, offset):
        offset = offset.replace('[', "")
        offset = offset.replace(']', "")
        return int(offset, base = 16)

    # Parse control code 
    def ParseControlCode(self, Content, ControlCodes):
       raise NoParsingEffort
   
    # Build the control-flow graph
    def BuildCFG(self, Blocks):
        # No need to process single basic block case
        if len(Blocks) == 1:
            return Blocks

        # Handle the multi-block case
        JumpTargets = {}
        for i in range(len(Blocks)):
            CurrBB = Blocks[i]
            # Handle branch target case: the branch instruciton locates in current basic block
            self.CheckAndAddTarget(CurrBB, CurrBB.GetBranchTarget(), JumpTargets)
 
            # Handle the direct target case: the next basic block contains exit instruction
            if i < len(Blocks) - 1:
                self.CheckAndAddTarget(CurrBB, CurrBB.GetDirectTarget(Blocks[i + 1]), JumpTargets)

        MergedTo = {}
        NewBlocks = []
        CurrBB = None
        for i in range(len(Blocks)):
            NextBB = Blocks[i]
            # Add CFG connection to its jump source
            if NextBB.addr in JumpTargets:
                for TargetBB in JumpTargets[NextBB.addr]:
                    if TargetBB in MergedTo:
                        TargetBB = MergedTo[TargetBB]
                    
                    TargetBB.AddSucc(NextBB)
                    NextBB.AddPred(TargetBB)
                # Reset current basic block, i.e. restart potential merging
                CurrBB = None
                
            # Handle the basic block merge case
            if CurrBB != None and NextBB.addr not in JumpTargets:
                # Merge two basic blocks
                CurrBB.Merge(NextBB)
                MergedTo[NextBB] = CurrBB

                continue
            
            if CurrBB == None:
                # Reset current basic block
                CurrBB = NextBB
                # Add current basic block to translated block list
                NewBlocks.append(CurrBB)

        for NewBB in NewBlocks:
            NewBB.EraseRedundency()
            # NewBB.dump()
                
        return NewBlocks

    #Create the control-flow graph
    def CreateCFG(self, Blocks):
        # No need to process single basic block case
        if len(Blocks) == 1:
            return Blocks

        for BB in Blocks:
            BB.EraseRedundency()

        NonEmptyBlocks = []
        for BB in Blocks:
            if BB.IsEmpty():
                for Pred in BB._preds:
                    if BB in Pred._succs:
                        Pred._succs.remove(BB)
                    for Succ in BB._succs:
                        Pred.AddSucc(Succ)
                        Succ.AddPred(Pred)
                for Succ in BB._succs:
                    if BB in Succ._preds:
                        Succ._preds.remove(BB)
            else:
                NonEmptyBlocks.append(BB)

        return NonEmptyBlocks
    
    # Check if the target address is legal, then add the target address associated with its jump source
    def CheckAndAddTarget(self, CurrBB, TargetAddr, JumpTargets):
        if TargetAddr > 0:
            if TargetAddr not in JumpTargets:
                JumpTargets[TargetAddr] = []
            JumpTargets[TargetAddr].append(CurrBB)

    # Create def-use chain
    def CreateDefUse(self, Insts):
        DU = DefUse()

        # The table of current definition
        CurrDefs = {}
        
        # Iterate through instructions
        #for Inst in Insts:
            
            # Check the use and connect the defs
            
            # Get def and put on current defs table

            #Inst.controlcode.dump()
