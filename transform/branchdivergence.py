import typing as t

from sir.module import Module
from sir.function import Function
from sir.basicblock import BasicBlock
from sir.instruction import Instruction


class BranchDivergence:
    def apply(self, module: Module):

        defuse_table = {}

        for func in t.cast(list[Function], module.functions):
            for block in t.cast(list[BasicBlock], func.blocks):
                for inst in t.cast(list[Instruction], block.instructions):

                    for use in inst.GetUses():
                        if all((use.IsReg and use.Reg)):
                            pass


                    # if 'S2R' in inst.opcodes:  # thread id loaded into register
                    #     breakpoint()

                    # if inst.IsBranch():
                
                    # deff = inst.GetDef()
                    # if all((deff, deff.IsReg, deff.Reg)):
                        # breakpoint()
                        # reg_defs[deff.Reg] = inst
                    
            #TODO :: Traverse the CFG to obtain a list of basic blocks to work with 
                #Hint: The entry block is the first block in the function
                #Hint: See function.py and basicblock.py

            #TODO :: Construct global def-use table
                #Hint: See instruction.py and operand.py
                #Hint: Instruction.GetDef() and Instruction.GetUse() return
                #      registers.
                #Hint: Tricky: a register name can store multiple potential 
                #      definitions from multiple predecessor basic blocks.
                #Hint: Use an iterative approach to handle loops.

            #TODO :: Find thread ID dependent instructions 
                #Hint: opcode "S2R" is used to load thread ID into a register

            #TODO :: Implement an iterative algorithm to propagate thread ID dependency across instructions

            #TODO :: Update the list below with the branch divergence instruction IDs   
            # Please donot change the name of this function
            # module.branch_divergence_insts.append(...)
            
